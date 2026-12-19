import React, { useState, useEffect, useCallback } from 'react';
import './App.css';
import { graduationApi } from './api/graduationApi';
import ConditionSelector from './components/ConditionSelector';
import RequirementTable from './components/RequirementTable';
import ResultDashboard from './components/ResultDashboard';
import SourceCollection from './components/SourceCollection';
import ChatbotModal from './components/ChatbotModal';

import grandlyLogo from './assets/Grandly.png';
import sswSymbol from './assets/ssw-symbol.png';
import graduationCapImg from './assets/graduation-cap.png';
import checklistImg from './assets/checklist.png';
import diplomaImg from './assets/diploma.png';
import accentsImg from './assets/accents.png';

export default function App() {
  const [currentStep, setCurrentStep] = useState(1);
  const [requirementsData, setRequirementsData] = useState(null);
  const [trackItems, setTrackItems] = useState([]);
  const [condition, setCondition] = useState(null);
  const [checkResult, setCheckResult] = useState(null);
  const [codeMap, setCodeMap] = useState([]);
  const [errorMessage, setErrorMessage] = useState('');

  // 앱 진입 시 백엔드 상태 확인(/api/health) 및 항목 코드표(/api/codes) 연동
  useEffect(() => {
    let isMounted = true;

    const initBackendConnection = async () => {
      try {
        await graduationApi.checkHealth();
        const codesData = await graduationApi.getCodes();
        if (isMounted) {
          setCodeMap(Array.isArray(codesData) ? codesData : []);
        }
      } catch (err) {
        if (isMounted) {
          setErrorMessage(
            '백엔드 서버와 연결되지 않았습니다. 서버 실행 상태를 확인해 주세요.'
          );
        }
      }
    };

    initBackendConnection();

    return () => {
      isMounted = false;
    };
  }, []);

  const handleRequirementsLoaded = ({ requirements, trackItems, condition }) => {
    setRequirementsData(requirements);
    setTrackItems(trackItems);
    setCondition(condition);
    setCheckResult(null);
    setErrorMessage('');
    setCurrentStep(2);
  };

  const handleCheckSuccess = (result) => {
    setCheckResult(result);
    setErrorMessage('');
    setCurrentStep(3);
  };

  const handleError = useCallback((msg) => {
    setErrorMessage(msg);
  }, []);

  const handleDiagnosisClick = () => {
    if (currentStep === 4 && requirementsData) {
      setCurrentStep(checkResult ? 3 : 2);
    } else {
      setCurrentStep(1);
    }
  };

  const renderStepIndicator = () => (
    <nav className="step-nav" aria-label="진행 단계">
      <button
        type="button"
        className={`step-item ${currentStep === 1 ? 'active' : ''}`}
        onClick={() => setCurrentStep(1)}
      >
        <span className="step-circle">01</span>
        <span className="step-label">학적 정보 입력</span>
      </button>

      <div className="step-connector" />

      <button
        type="button"
        className={`step-item ${currentStep === 2 ? 'active' : ''}`}
        onClick={() => requirementsData && setCurrentStep(2)}
        disabled={!requirementsData}
      >
        <span className="step-circle">02</span>
        <span className="step-label">학점 입력</span>
      </button>

      <div className="step-connector" />

      <button
        type="button"
        className={`step-item ${currentStep === 3 ? 'active' : ''}`}
        onClick={() => checkResult && setCurrentStep(3)}
        disabled={!checkResult}
      >
        <span className="step-circle">03</span>
        <span className="step-label">판정 결과</span>
      </button>
    </nav>
  );

  return (
    <div className="app-wrapper">
      {/* 배경 성신여대 심벌 & 블러 */}
      <div className="bg-symbol-layer" aria-hidden="true">
        <img src={sswSymbol} alt="" />
      </div>
      <div className="bg-blur-overlay" aria-hidden="true" />

      {/* 상단 내비게이션 */}
      <header className="top-navbar">
        <div className="navbar-left">
          <button
            type="button"
            className="brand-logo-btn"
            onClick={() => setCurrentStep(1)}
          >
            <img src={grandlyLogo} alt="Grandly 로고" className="brand-logo-img" />
            <span className="brand-logo-text">Grandly</span>
          </button>

          <nav className="desktop-nav-links" aria-label="메인 메뉴">
            <button
              type="button"
              className={`nav-link-btn ${
                currentStep === 1 || currentStep === 2 || currentStep === 3
                  ? 'active'
                  : ''
              }`}
              onClick={handleDiagnosisClick}
            >
              졸업요건 진단
            </button>
            <button
              type="button"
              className={`nav-link-btn ${currentStep === 4 ? 'active' : ''}`}
              onClick={() => setCurrentStep(4)}
            >
              자료 모아보기
            </button>
          </nav>
        </div>

        <div className="navbar-right">
          {condition && currentStep !== 1 && (
            <div className="condition-pill-header">
              <span>{condition.year}학번</span>
              <span>·</span>
              <span>
                {condition.college}
                {condition.department ? ` ${condition.department}` : ''}
              </span>
            </div>
          )}

          {/* 모바일 전용 우측 상단 자료 모아보기(보라색 폴더 아이콘) 버튼 */}
          <button
            type="button"
            className={`mobile-source-btn ${currentStep === 4 ? 'active' : ''}`}
            onClick={() => setCurrentStep(4)}
            aria-label="자료 모아보기"
            title="자료 모아보기"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z" />
            </svg>
          </button>
        </div>
      </header>

      {/* 메인 영역 */}
      <main className="main-container">
        {errorMessage && <div className="error-box">{errorMessage}</div>}

        {currentStep === 1 && (
          <div className="step1-grid">
            <section className="hero-section">
              <div className="hero-pill">
                <span className="hero-pill-dot" />
                <span>졸업요건 간편 진단</span>
              </div>

              <h1 className="hero-title">
                <span className="hero-title-row">
                  <span>졸업까지</span>
                  <img
                    src={grandlyLogo}
                    alt=""
                    className="hero-inline-logo"
                    aria-hidden="true"
                  />
                </span>
                <br />
                얼마나 남았을까요?
              </h1>

              <p className="hero-subtitle">
                입학년도와 전공, 지금까지 이수한 학점을 입력하면
                <br />
                남은 졸업요건을 한눈에 확인할 수 있어요.
              </p>

              <div className="hero-illustration" aria-hidden="true">
                <img src={checklistImg} alt="" className="illus-checklist" />
                <img src={graduationCapImg} alt="" className="illus-cap" />
                <img src={diplomaImg} alt="" className="illus-diploma" />
                <img src={accentsImg} alt="" className="illus-accents" />
              </div>
            </section>

            <section className="step-flow-column">
              {renderStepIndicator()}
              <ConditionSelector
                onRequirementsLoaded={handleRequirementsLoaded}
                onError={handleError}
              />
            </section>
          </div>
        )}

        {currentStep === 2 && (
          <div className="step-center-wrapper">
            {renderStepIndicator()}
            <RequirementTable
              requirementsData={requirementsData}
              trackItems={trackItems}
              condition={condition}
              codeMap={codeMap}
              onCheckSuccess={handleCheckSuccess}
              onError={handleError}
            />
          </div>
        )}

        {currentStep === 3 && (
          <div className="step-center-wrapper">
            {renderStepIndicator()}
            <ResultDashboard
              checkResult={checkResult}
              onOpenSources={() => setCurrentStep(4)}
            />
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setCurrentStep(2)}
              style={{ maxWidth: '220px' }}
            >
              ← 학점 다시 수정하기
            </button>
          </div>
        )}

        {currentStep === 4 && (
          <div className="step-center-wrapper">
            <SourceCollection
              condition={condition}
              onBack={() => setCurrentStep(checkResult ? 3 : 1)}
            />
          </div>
        )}
      </main>

      <ChatbotModal condition={condition} />
    </div>
  );
}