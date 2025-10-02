import ffmpeg
import os

def extract_audio(video_path, output_path=None):
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    if output_path is None:
        base_name = os.path.splitext(video_path)[0]
        output_path = f"{base_name}.m4a"
    
    try:
        stream = ffmpeg.input(video_path)
        
        try:
            stream_copy = ffmpeg.output(stream, output_path, acodec='copy', vn=None)
            ffmpeg.run(stream_copy, overwrite_output=True, quiet=True, capture_stderr=True)
            print(f"Audio extracted to: {output_path} (direct copy)")
        except ffmpeg.Error:
            print("Direct copy failed, re-encoding audio...")
            stream = ffmpeg.input(video_path)
            stream_encode = ffmpeg.output(stream, output_path, acodec='aac', vn=None, audio_bitrate='128k')
            ffmpeg.run(stream_encode, overwrite_output=True, quiet=True)
            print(f"Audio extracted to: {output_path} (re-encoded)")
        
        return output_path
    except ffmpeg.Error as e:
        raise Exception(f"FFmpeg error: {e.stderr.decode() if e.stderr else str(e)}")
