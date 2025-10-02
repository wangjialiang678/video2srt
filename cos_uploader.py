import os
import sys
from qcloud_cos import CosConfig, CosS3Client
from urllib.parse import quote

class COSUploader:
    def __init__(self, secret_id, secret_key, region, bucket):
        self.region = region
        self.bucket = bucket
        
        config = CosConfig(
            Region=region,
            SecretId=secret_id,
            SecretKey=secret_key
        )
        self.client = CosS3Client(config)
    
    def _upload_progress(self, consumed_bytes, total_bytes):
        if total_bytes:
            percent = int(100 * consumed_bytes / total_bytes)
            mb_consumed = consumed_bytes / 1024 / 1024
            mb_total = total_bytes / 1024 / 1024
            sys.stdout.write(f'\rUploading: {percent}% ({mb_consumed:.2f}/{mb_total:.2f} MB)')
            sys.stdout.flush()
            if consumed_bytes >= total_bytes:
                sys.stdout.write('\n')
    
    def upload_file(self, local_path, cos_key=None):
        if cos_key is None:
            cos_key = f"asr/{os.path.basename(local_path)}"
        
        try:
            file_size = os.path.getsize(local_path)
            print(f"Uploading to COS: {cos_key} ({file_size} bytes)")
            
            response = self.client.upload_file(
                Bucket=self.bucket,
                LocalFilePath=local_path,
                Key=cos_key,
                PartSize=10,
                MAXThread=10,
                EnableMD5=False,
                progress_callback=self._upload_progress
            )
            
            self.client.put_object_acl(
                Bucket=self.bucket,
                Key=cos_key,
                ACL='public-read'
            )
            
            url = self._get_file_url(cos_key)
            print(f"Upload completed: {url}")
            return url
            
        except Exception as e:
            raise Exception(f"COS upload failed: {e}")
    
    def _get_file_url(self, cos_key):
        encoded_key = quote(cos_key, safe='/')
        return f"https://{self.bucket}.cos.{self.region}.myqcloud.com/{encoded_key}"
    
    def delete_file(self, cos_key):
        try:
            self.client.delete_object(
                Bucket=self.bucket,
                Key=cos_key
            )
            print(f"Deleted from COS: {cos_key}")
        except Exception as e:
            print(f"Warning: Failed to delete from COS: {e}")
