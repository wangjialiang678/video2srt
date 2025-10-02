#!/usr/bin/env python3
import argparse
import os
import sys
from dotenv import load_dotenv
from audio_extractor import extract_audio
from tencent_asr import TencentASR
from srt_generator import generate_srt
from cos_uploader import COSUploader

def load_config():
    load_dotenv()
    
    secret_id = os.getenv('TENCENT_SECRET_ID')
    secret_key = os.getenv('TENCENT_SECRET_KEY')
    cos_region = os.getenv('COS_REGION')
    cos_bucket = os.getenv('COS_BUCKET')
    
    if not secret_id or not secret_key:
        print("Error: TENCENT_SECRET_ID and TENCENT_SECRET_KEY must be set in .env file")
        print("Please copy .env.example to .env and fill in your credentials")
        sys.exit(1)
    
    if not cos_region or not cos_bucket:
        print("Error: COS_REGION and COS_BUCKET must be set in .env file")
        print("Please configure your COS bucket settings")
        sys.exit(1)
    
    return {
        'secret_id': secret_id,
        'secret_key': secret_key,
        'engine_model_type': os.getenv('ENGINE_MODEL_TYPE', '16k_zh'),
        'cos_region': cos_region,
        'cos_bucket': cos_bucket
    }

def main():
    parser = argparse.ArgumentParser(description='Convert MP4 video to SRT subtitles using Tencent Cloud ASR')
    parser.add_argument('video', help='Input video file path')
    parser.add_argument('-a', '--audio', help='Output audio file path (optional)')
    parser.add_argument('-s', '--subtitle', help='Output subtitle file path (optional)')
    parser.add_argument('--keep-audio', action='store_true', help='Keep extracted audio file')
    parser.add_argument('--keep-cos', action='store_true', help='Keep uploaded file on COS')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.video):
        print(f"Error: Video file not found: {args.video}")
        sys.exit(1)
    
    config = load_config()
    
    base_name = os.path.splitext(args.video)[0]
    audio_path = args.audio if args.audio else f"{base_name}.m4a"
    srt_path = args.subtitle if args.subtitle else f"{base_name}.srt"
    
    cos_key = None
    
    try:
        print(f"Step 1: Extracting audio from video...")
        extract_audio(args.video, audio_path)
        
        print(f"\nStep 2: Uploading audio to COS...")
        cos = COSUploader(
            config['secret_id'],
            config['secret_key'],
            config['cos_region'],
            config['cos_bucket']
        )
        cos_key = f"asr/{os.path.basename(audio_path)}"
        audio_url = cos.upload_file(audio_path, cos_key)
        
        print(f"\nStep 3: Recognizing speech using Tencent Cloud ASR...")
        asr = TencentASR(
            config['secret_id'],
            config['secret_key'],
            config.get('engine_model_type', '16k_zh')
        )
        segments = asr.recognize_url(audio_url)
        
        print(f"\nStep 4: Generating SRT subtitle file...")
        generate_srt(segments, srt_path)
        
        if not args.keep_audio and args.audio is None:
            os.remove(audio_path)
            print(f"\nTemporary audio file removed: {audio_path}")
        
        if not args.keep_cos and cos_key:
            cos.delete_file(cos_key)
        
        print(f"\n✓ Done! Subtitle file created: {srt_path}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        if cos_key and not args.keep_cos:
            try:
                cos = COSUploader(
                    config['secret_id'],
                    config['secret_key'],
                    config['cos_region'],
                    config['cos_bucket']
                )
                cos.delete_file(cos_key)
            except:
                pass
        sys.exit(1)

if __name__ == '__main__':
    main()
