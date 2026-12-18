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

const LOGIN_STORAGE_KEY = 'grandly_is_logged_in';
const ACADEMIC_STORAGE_KEY = 'grandly_saved_academic_info';

function loadSavedAcademicInfo() {
  try {
    const isLoggedIn = localStorage.getItem(LOGIN_STORAGE_KEY) === 'true';
    if (!isLoggedIn) return null;
    const raw = localStorage.getItem(ACADEMIC_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export default function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(() => {
    try {
      return localStorage.getItem(LOGIN_STORAGE_KEY) === 'true';
    } catch {
      return false;
    }
  });

  const [savedInfo] = useState(() => loadSavedAcademicInfo());

  const [currentStep, setCurrentStep] = useState(1);
  const [requirementsData, setRequirementsData] = useState(
    () => savedInfo?.requirements || null
  );
  const [trackItems, setTrackItems] = useState(() => savedInfo?.trackItems || []);
  const [condition, setCondition] = useState(() => savedInfo?.condition || null);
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

  const saveAcademicToStorage = (info) => {
    try {
      localStorage.setItem(ACADEMIC_STORAGE_KEY, JSON.stringify(info));
    } catch {
      // ignore storage error
    }
  };

  const handleRequirementsLoaded = ({ requirements, trackItems, condition }) => {
    setRequirementsData(requirements);
    setTrackItems(trackItems);
    setCondition(condition);
    setCheckResult(null);
    setErrorMessage('');

    if (isLoggedIn) {
      saveAcademicToStorage({ requirements, trackItems, condition });
    }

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

  // 로그인 / 로그아웃 전환
  const handleToggleLogin = () => {
    if (isLoggedIn) {
      setIsLoggedIn(false);
      setRequirementsData(null);
      setTrackItems([]);
      setCondition(null);
      setCheckResult(null);
      setCurrentStep(1);
      try {
        localStorage.removeItem(LOGIN_STORAGE_KEY);
        localStorage.removeItem(ACADEMIC_STORAGE_KEY);
      } catch {
        // ignore storage error
      }
    } else {
      setIsLoggedIn(true);
      try {
        localStorage.setItem(LOGIN_STORAGE_KEY, 'true');
        if (requirementsData && condition) {
          saveAcademicToStorage({
            requirements: requirementsData,
            trackItems,
            condition,
          });
        }
      } catch {
        // ignore storage error
      }
    }
  };

  // 홈(졸업요건 진단) 버튼 클릭: 로그인 + 저장된 학적 정보 있으면 2단계, 아니면 1단계
  const handleHomeClick = () => {
    if (isLoggedIn && requirementsData) {
      setCurrentStep(2);
    } else {
      setCurrentStep(1);
    }
  };

  // 내 정보(사람 아이콘) 클릭: 비로그인이면 안내, 로그인이면 1단계(학적 정보 확인/수정)
  const handleMyInfoClick = () => {
    if (!isLoggedIn) {
      alert('로그인 후 이용할 수 있습니다.');
      return;
    }
    setCurrentStep(1);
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
                isLoggedIn && currentStep === 1 ? 'active' : ''
              }`}
              onClick={handleMyInfoClick}
            >
              내 정보
            </button>
            <button
              type="button"
              className={`nav-link-btn ${
                currentStep === 2 || currentStep === 3 || (!isLoggedIn && currentStep === 1)
                  ? 'active'
                  : ''
              }`}
              onClick={handleHomeClick}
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
          <button
            type="button"
            className="login-btn"
            onClick={handleToggleLogin}
          >
            {isLoggedIn ? '로그아웃' : '로그인'}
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

      {/* 모바일 하단 탭바 */}
      <nav className="mobile-bottom-nav" aria-label="모바일 메뉴">
        <button
          type="button"
          className={`mobile-tab-btn ${currentStep === 4 ? 'active' : ''}`}
          onClick={() => setCurrentStep(4)}
          aria-label="자료 모아보기"
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z" />
          </svg>
        </button>

        <button
          type="button"
          className={`mobile-tab-btn ${
            currentStep === 1 || currentStep === 2 || currentStep === 3 ? 'active' : ''
          }`}
          onClick={handleHomeClick}
          aria-label="졸업요건 진단"
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 3l9 8h-3v9h-5v-6H11v6H6v-9H3l9-8z" />
          </svg>
        </button>

        <button
          type="button"
          className={`mobile-tab-btn ${isLoggedIn && currentStep === 1 ? 'active' : ''}`}
          onClick={handleMyInfoClick}
          aria-label="내 정보"
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="8" r="4" />
            <path d="M4 20c0-4 4-6 8-6s8 2 8 6" />
          </svg>
        </button>
      </nav>

      <ChatbotModal condition={condition} />
    </div>
  );
}