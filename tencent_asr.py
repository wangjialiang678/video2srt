import json
import time
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.asr.v20190614 import asr_client, models

class TencentASR:
    def __init__(self, secret_id, secret_key, engine_model_type="16k_zh"):
        self.cred = credential.Credential(secret_id, secret_key)
        self.client = asr_client.AsrClient(self.cred, "ap-guangzhou")
        self.engine_model_type = engine_model_type
    
    def recognize_url(self, audio_url):
        try:
            req = models.CreateRecTaskRequest()
            params = {
                "EngineModelType": self.engine_model_type,
                "ChannelNum": 1,
                "ResTextFormat": 3,
                "SourceType": 0,
                "Url": audio_url
            }
            req.from_json_string(json.dumps(params))
            
            resp = self.client.CreateRecTask(req)
            task_id = resp.Data.TaskId
            print(f"Recognition task created: {task_id}")
            
            return self._wait_for_result(task_id)
            
        except TencentCloudSDKException as e:
            raise Exception(f"Tencent Cloud SDK error: {e}")
    
    def _wait_for_result(self, task_id):
        req = models.DescribeTaskStatusRequest()
        params = {"TaskId": task_id}
        req.from_json_string(json.dumps(params))
        
        max_retries = 300
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                resp = self.client.DescribeTaskStatus(req)
                status = resp.Data.Status
                
                if status == 2:
                    print("Recognition completed")
                    result_detail = getattr(resp.Data, 'ResultDetail', None)
                    if result_detail:
                        segments = self._parse_result_detail(result_detail)
                        if segments:
                            return segments
                        print("ResultDetail parsing failed, falling back to Result field")
                    
                    return self._parse_result(resp.Data.Result)
                elif status == 3:
                    error_msg = getattr(resp.Data, 'ErrorMsg', 'Unknown error')
                    raise Exception(f"Recognition failed: {error_msg}")
                else:
                    elapsed = (retry_count + 1) * 3
                    print(f"Recognition in progress... ({elapsed}s elapsed)")
                    time.sleep(3)
                    retry_count += 1
                    
            except TencentCloudSDKException as e:
                raise Exception(f"Error checking task status: {e}")
        
        raise Exception("Recognition timeout")
    
    def _parse_result_detail(self, result_detail):
        print(f"\n=== Raw ResultDetail type: {type(result_detail)} ===")
        print(f"ResultDetail (first 1000 chars): {str(result_detail)[:1000]}")
        print(f"=== End ResultDetail ===\n")
        
        segments = []
        
        try:
            if isinstance(result_detail, str):
                if not result_detail.strip():
                    return []
                detail_list = json.loads(result_detail)
            elif isinstance(result_detail, list):
                detail_list = result_detail
            else:
                detail_list = [result_detail] if result_detail else []
            
            for sentence in detail_list:
                if isinstance(sentence, dict):
                    text = sentence.get('FinalSentence', '')
                    start_ms = sentence.get('StartMs', 0)
                    end_ms = sentence.get('EndMs', 0)
                else:
                    text = getattr(sentence, 'FinalSentence', '')
                    start_ms = getattr(sentence, 'StartMs', 0)
                    end_ms = getattr(sentence, 'EndMs', 0)
                
                if text:
                    segment = {
                        'text': text,
                        'start_time': start_ms / 1000.0,
                        'end_time': end_ms / 1000.0
                    }
                    segments.append(segment)
            
            print(f"Parsed {len(segments)} segments from ResultDetail")
            return segments
        except Exception as e:
            print(f"Error parsing ResultDetail: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _parse_result(self, result_text):
        import re
        
        print(f"\n=== Raw result text (first 1000 chars) ===")
        print(result_text[:1000])
        print(f"=== End raw result ===\n")
        
        segments = []
        
        try:
            result = json.loads(result_text)
            
            if isinstance(result, list):
                for item in result:
                    if 'word_list' in item:
                        for word in item['word_list']:
                            segment = {
                                'text': word.get('word', ''),
                                'start_time': word.get('start_time', 0) / 1000.0,
                                'end_time': word.get('end_time', 0) / 1000.0
                            }
                            segments.append(segment)
                    else:
                        segment = {
                            'text': item.get('text', ''),
                            'start_time': item.get('start_time', 0) / 1000.0,
                            'end_time': item.get('end_time', 0) / 1000.0
                        }
                        segments.append(segment)
            
            if segments:
                return segments
        except json.JSONDecodeError:
            pass
        
        lines = result_text.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            match = re.match(r'\[(\d+):(\d+\.\d+),(\d+):(\d+\.\d+)\]\s+(.*)', line)
            if match:
                start_min = int(match.group(1))
                start_sec = float(match.group(2))
                end_min = int(match.group(3))
                end_sec = float(match.group(4))
                text = match.group(5)
                
                start_time = start_min * 60 + start_sec
                end_time = end_min * 60 + end_sec
                
                segment = {
                    'text': text,
                    'start_time': start_time,
                    'end_time': end_time
                }
                segments.append(segment)
        
        if not segments:
            print(f"Warning: No segments parsed from result")
            print(f"Result text: {result_text[:500]}")
        
        return segments
