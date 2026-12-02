@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"

if not exist "%PY%" (
  echo [ERROR] 프로젝트 가상환경을 찾을 수 없습니다: .venv\Scripts\python.exe
  echo 기존 프로젝트 폴더의 .venv를 보존했는지 확인하세요.
  pause
  exit /b 1
)

echo.
echo [1/3] Python 라이브러리 확인 중...
"%PY%" -c "import chromadb, sentence_transformers" >nul 2>&1
if errorlevel 1 (
  echo [INFO] RAG 라이브러리 설치 중...
  "%PY%" -m pip install -r requirements-rag.txt
  if errorlevel 1 (
    echo [ERROR] RAG 라이브러리 설치에 실패했습니다. 인터넷 연결과 pip 오류를 확인하세요.
    pause
    exit /b 1
  )
)

"%PY%" -c "import streamlit" >nul 2>&1
if errorlevel 1 (
  echo [INFO] Streamlit 설치 중...
  "%PY%" -m pip install -r requirements-chatbot.txt
  if errorlevel 1 (
    echo [ERROR] Streamlit 설치에 실패했습니다.
    pause
    exit /b 1
  )
)

echo.
echo [2/3] Ollama 서버 확인 중...
where ollama >nul 2>&1
if errorlevel 1 (
  echo [WARNING] Ollama 명령을 찾지 못했습니다. https://ollama.com/download/windows 에서 설치하세요.
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ok=$false; try { Invoke-RestMethod -Uri 'http://localhost:11434/api/tags' -TimeoutSec 2 | Out-Null; $ok=$true } catch { try { Start-Process -FilePath 'ollama' -ArgumentList 'serve' -WindowStyle Hidden; for($i=0;$i -lt 10;$i++){ Start-Sleep -Seconds 1; try { Invoke-RestMethod -Uri 'http://localhost:11434/api/tags' -TimeoutSec 2 | Out-Null; $ok=$true; break } catch {} } } catch {} }; if (-not $ok) { Write-Host '[WARNING] Ollama 서버에 연결되지 않았습니다. Ollama 앱을 실행하세요.'; exit 1 }"
  if errorlevel 1 echo [WARNING] Ollama가 꺼져 있거나 연결할 수 없습니다. 데이터 조회형 질문은 사용할 수 있지만 Qwen 생성 답변은 제한됩니다.
)

where ollama >nul 2>&1
if not errorlevel 1 (
  ollama list | findstr /I "qwen3:0.6b" >nul
  if errorlevel 1 echo [WARNING] Qwen 모델이 보이지 않습니다. 새 PowerShell에서 ollama pull qwen3:0.6b 를 실행하세요.
)

echo.
echo [3/3] 로컬 구성 확인 중...
"%PY%" src\health_check.py
if errorlevel 1 (
  echo.
  echo [ERROR] 필수 파일, 라이브러리 또는 ChromaDB 컬렉션 확인에 실패했습니다.
  echo 기존 vector_db 폴더가 있는지 확인하세요. 기존 DB를 지우지 마세요.
  pause
  exit /b 1
)

echo.
echo [3/3] 핵심 회귀 테스트 실행 중...
"%PY%" src\test_query_parser.py
if errorlevel 1 goto :test_failed
"%PY%" src\test_retriever.py
if errorlevel 1 goto :test_failed
"%PY%" src\test_answer_pipeline.py
if errorlevel 1 goto :test_failed
"%PY%" src\test_final_regression.py
if errorlevel 1 goto :test_failed

echo.
echo =====================================================
echo  Sungshin Graduation Chatbot
echo  Browser: http://127.0.0.1:8501
echo  종료하려면 이 창에서 Ctrl+C를 누르세요.
echo =====================================================
echo.
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
if errorlevel 1 (
  echo [ERROR] 챗봇 실행 중 오류가 발생했습니다.
  pause
)
endlocal
goto :eof

:test_failed
echo.
echo [ERROR] 회귀 테스트에서 실패가 발생했습니다. 챗봇을 실행하지 않습니다.
pause
exit /b 1
