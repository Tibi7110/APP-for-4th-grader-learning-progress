"""Read attached answers in memory and transcribe visual material with the OCR task."""
import base64
import binascii
import io
import posixpath
import re
import unicodedata
import zipfile
from pathlib import PurePath
from xml.etree import ElementTree

from .schemas import OCRResponse
from .service import invoke_task


MAX_FILES = 3
MAX_FILE_BYTES = 12 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024
MAX_REQUEST_BYTES = 4 * ((MAX_TOTAL_BYTES + 2) // 3) + 32 * 1024
MAX_TEXT = 6000
MAX_VISUAL_PAGES = 10
LONG_ANSWERS = {'composition', 'reasoning', 'reading', 'multi_step', 'long_text', 'open_text', 'open_ended'}
WRITTEN_ANSWERS = LONG_ANSWERS | {'number', 'numeric', 'fraction', 'short_text', 'grammar', 'fill_blank'}
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif', '.tif', '.tiff'}
_WORD_NS = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
_MATH_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
_DRAWING_NS = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
_REL_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


class OCRError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def _data_url(content_type, data):
    return f'data:{content_type};base64,{base64.b64encode(data).decode("ascii")}'


def _decode_files(files):
    if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
        raise OCRError(f'Atașează între 1 și {MAX_FILES} fișiere.')
    decoded, total = [], 0
    for file in files:
        if not isinstance(file, dict) or not isinstance(file.get('name'), str) or not isinstance(file.get('data'), str):
            raise OCRError('Fișierul atașat nu are un format valid.')
        name, encoded = file['name'], file['data']
        if len(name) > 250 or len(encoded) > 4 * ((MAX_FILE_BYTES + 2) // 3):
            raise OCRError('Un fișier poate avea cel mult 12 MB.', 413)
        try:
            data = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise OCRError('Fișierul atașat nu a putut fi citit.') from exc
        if not data or len(data) > MAX_FILE_BYTES:
            raise OCRError('Fișierul trebuie să aibă conținut și cel mult 12 MB.', 413)
        total += len(data)
        if total > MAX_TOTAL_BYTES:
            raise OCRError('Atașamentele pot avea cel mult 20 MB în total.', 413)
        decoded.append((PurePath(name).suffix.casefold(), data))
    return decoded


def _image_part(data):
    from PIL import Image, ImageOps

    try:
        with Image.open(io.BytesIO(data)) as original:
            if original.width * original.height > 32_000_000 or getattr(original, 'n_frames', 1) != 1:
                raise OCRError('Alege o fotografie individuală, de cel mult 32 megapixeli.')
            image = ImageOps.exif_transpose(original)
            image.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
            if image.mode in ('RGBA', 'LA') or 'transparency' in image.info:
                foreground = image.convert('RGBA')
                background = Image.new('RGB', image.size, 'white')
                background.paste(foreground, mask=foreground.getchannel('A'))
                image = background
            else:
                image = image.convert('RGB')
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=94)
    except OCRError:
        raise
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise OCRError('Imaginea nu poate fi citită. Încearcă o fotografie JPG, PNG sau WebP.') from exc
    # Re-encoding removes EXIF and other ancillary metadata.
    estimated_tokens = 4 * ((image.width + 31) // 32) * ((image.height + 31) // 32) + 100
    return {'type': 'input_image', 'image_url': _data_url('image/jpeg', output.getvalue()), 'detail': 'high'}, estimated_tokens, 1


def _pdf_part(data):
    from pypdf import PdfReader, PdfWriter

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise OCRError('PDF-ul este protejat cu parolă. Atașează o copie accesibilă.')
        count = len(reader.pages)
        if not 1 <= count <= MAX_VISUAL_PAGES:
            raise OCRError(f'PDF-ul trebuie să conțină între 1 și {MAX_VISUAL_PAGES} pagini.')
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        output = io.BytesIO()
        writer.write(output)
        if output.tell() > MAX_FILE_BYTES:
            raise OCRError('PDF-ul prelucrat depășește 12 MB.', 413)
    except OCRError:
        raise
    except Exception as exc:
        raise OCRError('Documentul PDF nu a putut fi deschis.') from exc
    # The new document contains the pages and does not copy the original metadata.
    return {'type': 'input_file', 'filename': 'raspuns.pdf', 'file_data': _data_url('application/pdf', output.getvalue()),
            'detail': 'high'}, 16_000 * count, count


def _text_part(text):
    return {'type': 'input_text', 'text': text}


def _read_text(data):
    try:
        text = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    except UnicodeError as exc:
        raise OCRError('Fișierul TXT trebuie să fie salvat în format UTF-8 sau UTF-16.') from exc
    if any(ord(char) < 32 and char not in '\r\n\t' for char in text):
        raise OCRError('Fișierul TXT conține date care nu sunt text.')
    return text


def _zip_read(archive, name, limit):
    with archive.open(name) as file:
        data = file.read(limit + 1)
    if len(data) > limit:
        raise OCRError('Conținutul documentului Word este prea mare.', 413)
    return data


def _docx_parts(data):
    parts, tokens, pages = [], 0, 0
    buffer = []

    def flush_text():
        if buffer:
            text = ''.join(buffer).strip()
            if text:
                parts.append(_text_part(text))
            buffer.clear()

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            root = ElementTree.fromstring(_zip_read(archive, 'word/document.xml', 2 * 1024 * 1024))
            relationships = {}
            if 'word/_rels/document.xml.rels' in archive.namelist():
                rels = ElementTree.fromstring(_zip_read(archive, 'word/_rels/document.xml.rels', 512 * 1024))
                relationships = {rel.get('Id'): rel.get('Target') for rel in rels if rel.get('TargetMode') != 'External'}
            for paragraph in root.iter(_WORD_NS + 'p'):
                for node in paragraph.iter():
                    if node.tag in (_WORD_NS + 't', _MATH_NS + 't'):
                        buffer.append(node.text or '')
                    elif node.tag in (_WORD_NS + 'br', _WORD_NS + 'cr', _WORD_NS + 'tab'):
                        buffer.append('\t' if node.tag.endswith('tab') else '\n')
                    elif node.tag == _DRAWING_NS + 'blip':
                        target = relationships.get(node.get(_REL_NS + 'embed'))
                        if not target:
                            raise OCRError('Imaginea din documentul Word trebuie încorporată. Poți atașa și un PDF.')
                        member = posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join('word', target))
                        if not member.startswith('word/media/'):
                            raise OCRError('Imaginea din documentul Word nu poate fi citită.')
                        flush_text()
                        part, estimated, count = _image_part(_zip_read(archive, member, MAX_FILE_BYTES))
                        parts.append(part)
                        tokens += estimated
                        pages += count
                        if pages > MAX_VISUAL_PAGES:
                            raise OCRError(f'Poți analiza cel mult {MAX_VISUAL_PAGES} imagini sau pagini odată.')
                buffer.append('\n')
            flush_text()
    except OCRError:
        raise
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError, OSError, RuntimeError) as exc:
        raise OCRError('Documentul Word nu a putut fi citit. Atașează un fișier DOCX valid.') from exc
    if not parts:
        raise OCRError('Documentul Word nu conține un răspuns lizibil.')
    return parts, tokens, pages


def _prepare_files(files):
    parts, estimated_tokens, pages = [], 0, 0
    for extension, data in _decode_files(files):
        if extension in IMAGE_EXTENSIONS:
            part, estimated, count = _image_part(data)
            new_parts = [part]
        elif extension == '.pdf':
            part, estimated, count = _pdf_part(data)
            new_parts = [part]
        elif extension == '.docx':
            new_parts, estimated, count = _docx_parts(data)
        elif extension == '.txt':
            new_parts, estimated, count = [_text_part(_read_text(data))], 0, 0
        else:
            raise OCRError('Format neacceptat. Atașează JPG, PNG, WebP, PDF, DOCX sau TXT.')
        parts.extend(new_parts)
        estimated_tokens += estimated
        pages += count
        if pages > MAX_VISUAL_PAGES:
            raise OCRError(f'Poți analiza cel mult {MAX_VISUAL_PAGES} imagini sau pagini odată.')
    text = '\n\n'.join(part['text'] for part in parts if part['type'] == 'input_text').strip()
    if len(text) > MAX_TEXT:
        raise OCRError('Răspunsul depășește 6 000 de caractere. Atașează doar rezolvarea exercițiului.')
    if sum(len(part.get('image_url', part.get('file_data', ''))) for part in parts) > MAX_REQUEST_BYTES:
        raise OCRError('Atașamentele prelucrate sunt prea mari. Încearcă mai puține pagini.', 413)
    return parts, text, estimated_tokens + len(text.encode('utf-8')), pages


def _local_transcription(text, answer_type, full_text):
    final_answer = None
    unclear = False
    if not full_text:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if lines:
            last = lines[-1]
            explicit = re.match(r'(?i)^(?:r[ăa]spuns(?:ul)?|rezultat(?:ul)?|r)\s*[:=]\s*(.+)$', last)
            if explicit:
                final_answer = explicit.group(1).strip()
            elif answer_type in ('number', 'numeric', 'fraction') and '=' in last:
                final_answer = last.rsplit('=', 1)[-1].strip() or None
            elif len(lines) == 1:
                final_answer = last
        unclear = final_answer is None
    return OCRResponse(text=text, final_answer=final_answer, unclear=unclear)


def _normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).split())


def extract_answer(files, question, settings, usage_tracker=None):
    answer_type = question['answer_type']
    if answer_type not in WRITTEN_ANSWERS:
        raise OCRError('Atașamentele sunt disponibile pentru exercițiile cu răspuns scris.')
    full_text = answer_type in LONG_ANSWERS and (answer_type != 'reading' or bool(question.get('rubric')))
    parts, text, estimated, pages = _prepare_files(files)
    if pages:
        response, status = invoke_task('ocr', {'subject': question['subject'], 'answer_type': answer_type,
                                               'response_format': 'full_text' if full_text else 'final_answer'},
                                       OCRResponse, settings, usage_tracker, content_parts=parts, additional_input_tokens=estimated)
        if response is None:
            messages = {'disabled': 'Activează AI din Spațiul adultului pentru a analiza fotografii și documente PDF.',
                        'not_configured': 'Configurează cheia API și modelul AI din Spațiul adultului.',
                        'budget_exhausted': 'Limita zilnică pentru AI a fost atinsă.'}
            raise OCRError(messages.get(status, 'Analiza OCR nu a reușit. Încearcă o fotografie mai clară sau mai puține pagini.'), 503)
    else:
        response = _local_transcription(text, answer_type, full_text)
    text = response.text.strip()
    if not text:
        raise OCRError('Nu am găsit text lizibil. Încearcă o fotografie mai clară sau alt document.', 422)
    if full_text:
        answer = text
    else:
        answer = (response.final_answer or '').strip()
        if answer and not re.search(r'(?<![\w/])' + re.escape(_normalized(answer)) + r'(?![\w/])', _normalized(text)):
            answer = ''
    reasoning = text if question['subject'] == 'math' and not full_text and text != answer else ''
    return {'text': text, 'answer': answer, 'reasoning': reasoning,
            'unclear': response.unclear or not answer or '[ilizibil]' in text.casefold(), 'ai_used': bool(pages)}
