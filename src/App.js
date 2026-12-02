import React, { useState, useEffect } from 'react';
import './App.css';
import { graduationApi } from './api/graduationApi';
import ConditionSelector from './components/ConditionSelector';
import RequirementTable from './components/RequirementTable';
import ResultDashboard from './components/ResultDashboard';
import SourceCollection from './components/SourceCollection';
import ChatbotModal from './components/ChatbotModal';

export default function App() {
  const [currentStep, setCurrentStep] = useState(1);
  const [requirementsData, setRequirementsData] = useState(null);
  const [trackItems, setTrackItems] = useState([]);
  const [condition, setCondition] = useState(null);
  const [checkResult, setCheckResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const [isServerConnected, setIsServerConnected] = useState(null);

  useEffect(() => {
    let isMounted = true;
    graduationApi
      .checkHealth()
      .then(() => {
        if (isMounted) setIsServerConnected(true);
      })
      .catch(() => {
        if (isMounted) setIsServerConnected(false);
      });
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

  const handleError = (msg) => {
    setErrorMessage(msg);
  };

  const conditionBadgeText = condition
    ? `성신여대 ${condition.year}학번 ${condition.college}${condition.department ? ` ${condition.department}` : ''}`
    : '성신여대 졸업요건 가이드';

  return (
    <div className="app-container">
      <header className="header-container">
        <h1 className="header-title">
          <span>🎓</span> Grandly
        </h1>
        <div className="header-badges">
          <span className="badge badge-info">{conditionBadgeText}</span>
          {isServerConnected === true && (
            <span className="badge badge-health-ok">● 백엔드 연결됨</span>
          )}
          {isServerConnected === false && (
            <span className="badge" style={{ background: '#fee2e2', color: '#b91c1c' }}>
              ● 백엔드 연결 안 됨
            </span>
          )}
          {isServerConnected === null && (
            <span className="badge badge-info">● 서버 확인 중...</span>
          )}
        </div>
      </header>

      <div style={{ display: 'flex', gap: '8px', marginBottom: '20px' }}>
        <button
          type="button"
          className={`btn ${currentStep === 1 ? 'btn-primary' : ''}`}
          onClick={() => setCurrentStep(1)}
          style={{ flex: 1, padding: '10px', fontSize: '13px' }}
        >
          1. 조건 선택
        </button>
        <button
          type="button"
          className={`btn ${currentStep === 2 ? 'btn-primary' : ''}`}
          onClick={() => requirementsData && setCurrentStep(2)}
          disabled={!requirementsData}
          style={{ flex: 1, padding: '10px', fontSize: '13px' }}
        >
          2. 학점 입력
        </button>
        <button
          type="button"
          className={`btn ${currentStep === 3 || currentStep === 4 ? 'btn-primary' : ''}`}
          onClick={() => checkResult && setCurrentStep(3)}
          disabled={!checkResult}
          style={{ flex: 1, padding: '10px', fontSize: '13px' }}
        >
          3. 판정 결과
        </button>
      </div>

      {errorMessage && <div className="error-box">{errorMessage}</div>}

      <main>
        {currentStep === 1 && (
          <ConditionSelector
            onRequirementsLoaded={handleRequirementsLoaded}
            onError={handleError}
          />
        )}

        {currentStep === 2 && (
          <RequirementTable
            requirementsData={requirementsData}
            trackItems={trackItems}
            condition={condition}
            onCheckSuccess={handleCheckSuccess}
            onError={handleError}
          />
        )}

        {currentStep === 3 && (
          <div>
            <ResultDashboard
              checkResult={checkResult}
              onOpenSources={() => setCurrentStep(4)}
            />
            <button
              type="button"
              className="btn"
              onClick={() => setCurrentStep(2)}
              style={{ marginTop: '12px', background: 'var(--border)' }}
            >
              ← 학점 다시 수정하기
            </button>
          </div>
        )}

        {currentStep === 4 && (
          <SourceCollection
            condition={condition}
            onBack={() => setCurrentStep(3)}
          />
        )}
      </main>

      <ChatbotModal condition={condition} />
    </div>
  );
}