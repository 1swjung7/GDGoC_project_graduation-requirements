import React, { useState } from 'react';
import './App.css';
import ConditionSelector from './components/ConditionSelector';
import RequirementTable from './components/RequirementTable';
import ResultDashboard from './components/ResultDashboard';
import ChatbotModal from './components/ChatbotModal';

export default function App() {
  const [currentStep, setCurrentStep] = useState(1);
  const [requirementsData, setRequirementsData] = useState(null);
  const [trackItems, setTrackItems] = useState([]);
  const [condition, setCondition] = useState(null);
  const [checkResult, setCheckResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');

  const handleRequirementsLoaded = ({ requirements, trackItems, condition }) => {
    setRequirementsData(requirements);
    setTrackItems(trackItems);
    setCondition(condition);
    setCheckResult(null);
    setCurrentStep(2);
  };

  const handleCheckSuccess = (result) => {
    setCheckResult(result);
    setCurrentStep(3);
  };

  const handleError = (msg) => {
    setErrorMessage(msg);
  };

  return (
    <div className="app-container">
      <header className="header-container">
        <h1 className="header-title">
          <span>🎓</span> Grandly
        </h1>
        <div className="header-badges">
          <span className="badge badge-info">성신여대 IT융합대학 컴퓨터공학과 졸업가이드</span>
          <span className="badge badge-health-ok">● 시뮬레이션 모드</span>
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
          className={`btn ${currentStep === 3 ? 'btn-primary' : ''}`}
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
            <ResultDashboard checkResult={checkResult} />
            <button
              type="button"
              className="btn"
              onClick={() => setCurrentStep(2)}
              style={{ marginTop: '16px', background: 'var(--border)' }}
            >
              ← 학점 다시 수정하기
            </button>
          </div>
        )}
      </main>

      <ChatbotModal condition={condition} />
    </div>
  );
}