import React, { useState, useCallback } from 'react';
import './App.css';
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

  return (
    <div className="app-container">
      <header className="header-container">
        <h1 className="header-title">
          <span>🎓</span> Grandly
        </h1>
        <div className="header-badges">
          <div className="badge badge-info header-condition-badge">
            {condition ? (
              <>
                <span className="badge-chunk">
                  성신여자대학교 {condition.year}학번
                </span>
                <span className="badge-chunk badge-chunk-dept">
                  {condition.college}
                  {condition.department ? ` ${condition.department}` : ''}
                </span>
              </>
            ) : (
              <span className="badge-chunk">성신여자대학교 졸업요건 가이드</span>
            )}
          </div>
        </div>
      </header>

      <nav className="step-nav" aria-label="진행 단계">
        <button
          type="button"
          className={`btn step-btn ${currentStep === 1 ? 'btn-primary' : ''}`}
          onClick={() => setCurrentStep(1)}
        >
          1. 조건 선택
        </button>
        <button
          type="button"
          className={`btn step-btn ${currentStep === 2 ? 'btn-primary' : ''}`}
          onClick={() => requirementsData && setCurrentStep(2)}
          disabled={!requirementsData}
        >
          2. 학점 입력
        </button>
        <button
          type="button"
          className={`btn step-btn ${
            currentStep === 3 || currentStep === 4 ? 'btn-primary' : ''
          }`}
          onClick={() => checkResult && setCurrentStep(3)}
          disabled={!checkResult}
        >
          3. 판정 결과
        </button>
      </nav>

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
              className="btn btn-secondary"
              onClick={() => setCurrentStep(2)}
              style={{ marginTop: '10px' }}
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