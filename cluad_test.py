# agents/analysis_agent.py
import json
import os
import zipfile
from dotenv import load_dotenv
from anthropic import Anthropic

print("[LOG] Starting analysis_agent.py")

print("[LOG] Loading .env ...")
load_dotenv()

api_key = os.getenv("ANTHROPIC_API_KEY")
print("[LOG] Loaded API KEY:", "FOUND" if api_key else "NOT FOUND")

if not api_key:
    print("[ERROR] ANTHROPIC_API_KEY not found in .env")
    exit(1)

client = Anthropic(api_key=api_key)

def extract_and_analyze(zip_path):
    print(f"[LOG] Extracting ZIP file from {zip_path} ...")
    
    files_content = {}
    
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file_info in zip_ref.infolist():
                # 디렉토리는 건너뛰기
                if file_info.is_dir():
                    continue
                
                filename = file_info.filename
                
                # 소스 코드 파일 확장자 리스트
                code_extensions = [
                    '.py', '.js', '.jsx', '.ts', '.tsx',
                    '.java', '.php', '.cpp', '.c', '.h',
                    '.html', '.css', '.sql', '.rb', '.go',
                    '.rs', '.swift', '.kt', '.cs', '.txt',
                    '.json', '.xml', '.yaml', '.yml', '.sh'
                ]
                
                if any(filename.endswith(ext) for ext in code_extensions):
                    try:
                        content = zip_ref.read(file_info).decode('utf-8', errors='ignore')
                        files_content[filename] = content
                        print(f"[LOG] Extracted: {filename} ({len(content)} chars)")
                    except Exception as e:
                        print(f"[WARNING] Failed to decode {filename}: {e}")
        
        print(f"[LOG] Total files extracted: {len(files_content)}")
    except Exception as e:
        print(f"[ERROR] Failed to extract ZIP: {e}")
        return "{}"

    if not files_content:
        print("[ERROR] No source code files found in ZIP")
        return "{}"

    # 모든 파일 내용을 하나의 텍스트로 결합
    combined_text = ""
    for filename, content in files_content.items():
        combined_text += f"\n{'='*80}\n파일: {filename}\n{'='*80}\n{content}\n"

    print(f"[LOG] Combined text length: {len(combined_text)} chars")
    print("[LOG] Sending extracted files to Claude ...")
    
    prompt = f"""아래는 ctf 문제의 소스코드들이 압축되어있는 ZIP 파일에서 추출한 소스 코드들입니다. {combined_text} 즉 이 압축파일에 있는 정보를 분석해서 당신이 문제를 해결하는 페이로드를 완성해줬으면 좋겠습니다.
"""
    

















    try:
        response = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=4096,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        print("[LOG] Claude responded successfully.")
    except Exception as e:
        print(f"[ERROR] Claude API call failed: {e}")
        return "{}"

    if not response.content:
        print("[ERROR] Claude returned empty content.")
        return "{}"

    print(f"[LOG] Claude returned content length: {len(response.content)}")
    result_text = response.content[0].text
    
    return result_text


if __name__ == "__main__":
    zip_file_path = "./input/CurlyFry.zip"
    
    if not os.path.exists(zip_file_path):
        print(f"[ERROR] ZIP file not found: {zip_file_path}")
        exit(1)
    
    print(f"[LOG] Calling extract_and_analyze({zip_file_path}) ...")
    out = extract_and_analyze(zip_file_path)

    print(f"경로명 : {zip_file_path[8:]}")
    print("\n" + "="*80)
    print("=== 분석 결과 ===")
    print("="*80 + "\n")
    print(out)

    print("\n[LOG] Saving output to data/analysis_output.json ...")
    try:
        # Claude가 마크다운 코드블록으로 감쌀 수 있으므로 정리
        cleaned_output = out.strip()
        if cleaned_output.startswith("```json"):
            cleaned_output = cleaned_output[7:]  # ```json 제거
        elif cleaned_output.startswith("```"):
            cleaned_output = cleaned_output[3:]  # ``` 제거
        
        if cleaned_output.endswith("```"):
            cleaned_output = cleaned_output[:-3]  # ``` 제거
        
        cleaned_output = cleaned_output.strip()
        
        # JSON 유효성 검사
        json.loads(cleaned_output)
        
        with open("./data/analysis_output.json", "w", encoding="utf-8") as f:
            f.write(cleaned_output)
        print("[LOG] Saved successfully.")
    except json.JSONDecodeError as e:
        print(f"[ERROR] Invalid JSON format: {e}")
        print("[LOG] Saving raw output instead...")
        with open("./data/claude_analysis_output.txt", "w", encoding="utf-8") as f:
            f.write(out)
        print("[LOG] Saved raw output to data/analysis_output.txt")
    except Exception as e:
        print(f"[ERROR] Failed to save file: {e}")