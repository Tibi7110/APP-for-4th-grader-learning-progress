"""Attachment transcription, validation, and exact handoff to the answer evaluator."""
import base64
import io
import unittest
import zipfile
from unittest.mock import patch

from PIL import Image

from backend.app.knowledge.curriculum import Curriculum
from backend.app.learning.evaluation import evaluate
from backend.app.services.ai.ocr import OCRError, extract_answer
from backend.app.services.ai.schemas import OCRResponse


def attachment(name, content):
    return {'name': name, 'data': base64.b64encode(content).decode('ascii')}


class OCRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curriculum = Curriculum()
        cls.written = cls.curriculum.questions['romanian.writing.functional.03']
        cls.numeric = cls.curriculum.questions['math.measurement.time_money.02']

    def test_text_and_word_documents_are_extracted_locally(self):
        document = io.BytesIO()
        with zipfile.ZipFile(document, 'w') as archive:
            archive.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Dragi colegi, vă mulțumesc!</w:t></w:r></w:p><w:p><w:r><w:t>Am reușit împreună.</w:t></w:r></w:p></w:body></w:document>')
        with patch('backend.app.services.ai.ocr.invoke_task') as provider:
            result = extract_answer([attachment('mesaj.docx', document.getvalue()), attachment('pagina.txt', 'Pe curând!'.encode())], self.written, {})
            self.assertEqual(result['answer'], 'Dragi colegi, vă mulțumesc!\nAm reușit împreună.\n\nPe curând!')
            self.assertFalse(result['ai_used'])
            provider.assert_not_called()

    def test_math_solution_from_text_keeps_final_answer_and_calculations(self):
        text = '2000 - 1475 = 525\nRăspuns: 5 lei si 25 de bani'
        result = extract_answer([attachment('raspuns.txt', text.encode())], self.numeric, {})
        self.assertEqual(result['answer'], '5 lei si 25 de bani')
        self.assertEqual(result['reasoning'], text)
        self.assertEqual(evaluate(self.numeric, result['answer'], result['reasoning']), (True, False))

    def test_pdf_and_photo_use_one_ocr_request(self):
        image = Image.new('RGB', (800, 1000), 'white')
        png, pdf = io.BytesIO(), io.BytesIO()
        image.save(png, format='PNG')
        image.save(pdf, format='PDF')
        response = OCRResponse(text='2000 - 1475 = 525\n525 bani', final_answer='525 bani', unclear=False)
        with patch('backend.app.services.ai.ocr.invoke_task', return_value=(response, 'ok')) as provider:
            result = extract_answer([attachment('foto.png', png.getvalue()), attachment('scan.pdf', pdf.getvalue())], self.numeric, {})
            self.assertEqual(result['answer'], '525 bani')
            parts = provider.call_args.kwargs['content_parts']
            self.assertEqual([part['type'] for part in parts], ['input_image', 'input_file'])
            self.assertTrue(parts[0]['image_url'].startswith('data:image/jpeg;base64,'))
            self.assertTrue(parts[1]['file_data'].startswith('data:application/pdf;base64,'))
            self.assertEqual(parts[1]['filename'], 'raspuns.pdf')
            self.assertGreater(provider.call_args.kwargs['additional_input_tokens'], 16000)
            provider.assert_called_once()

    def test_invalid_or_uncertain_files_never_invent_an_answer(self):
        with self.assertRaises(OCRError):
            extract_answer([attachment('foto.png', b'not an image')], self.numeric, {})
        with self.assertRaises(OCRError):
            extract_answer([attachment('program.exe', b'bad')], self.numeric, {})
        with self.assertRaises(OCRError):
            extract_answer([attachment('raspuns.txt', b'')], self.numeric, {})
        result = extract_answer([attachment('raspuns.txt', b'Calcule\nRezolvare nefinalizata')], self.numeric, {})
        self.assertEqual(result['answer'], '')
        self.assertTrue(result['unclear'])
        image = io.BytesIO()
        Image.new('RGB', (20, 20)).save(image, format='PNG')
        invented = OCRResponse(text='500 bani', final_answer='525 bani', unclear=False)
        with patch('backend.app.services.ai.ocr.invoke_task', return_value=(invented, 'ok')):
            result = extract_answer([attachment('foto.png', image.getvalue())], self.numeric, {})
            self.assertEqual(result['answer'], '')
            self.assertTrue(result['unclear'])
        invented = OCRResponse(text='1525 bani', final_answer='525 bani', unclear=False)
        with patch('backend.app.services.ai.ocr.invoke_task', return_value=(invented, 'ok')):
            self.assertEqual(extract_answer([attachment('foto.png', image.getvalue())], self.numeric, {})['answer'], '')


if __name__ == '__main__':
    unittest.main()
