import unittest
from unittest.mock import patch
from pathlib import Path
import json
from types import SimpleNamespace
from qualidade_pro import check_video

class QualityTests(unittest.TestCase):
    def run_probe(self, streams, duration):
        with patch("qualidade_pro.subprocess.run", return_value=SimpleNamespace(stdout=json.dumps({"streams":streams,"format":{"duration":duration}}))):
            return check_video(Path("test.mp4"))
    def test_valid(self):
        result=self.run_probe([{"codec_type":"video","codec_name":"h264","width":720,"height":1280},{"codec_type":"audio","codec_name":"aac"}],28)
        self.assertEqual(result["status"],"tecnica_ok")
    def test_invalid(self):
        result=self.run_probe([{"codec_type":"video","codec_name":"h264","width":1280,"height":720}],22)
        self.assertEqual(set(result["problemas"]),{"duracao","resolucao","audio_ausente_ou_codec"})
        self.assertEqual(result["status"],"revisar")

if __name__=="__main__":
    unittest.main()
