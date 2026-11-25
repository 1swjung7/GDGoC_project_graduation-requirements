import React, { useState, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';

export default function RequirementTable({
  requirementsData,
  trackItems,
  condition,
  onCheckSuccess,
  onError,
}) {
  const [completedCredits, setCompletedCredits] = useState({});
  const [totalCredits, setTotalCredits] = useState(0);
  const [isChecking, setIsChecking] = useState(false);

  useEffect(() => {
    if (!requirementsData) {
      setCompletedCredits({});
      setTotalCredits(0);
      return;
    }

    const initialMap = {};
    (requirementsData.inputFields || []).forEach((f) => {
      initialMap[f.code] = 0;
    });
    (trackItems || []).forEach((t) => {
      initialMap[t.code] = 0;
    });

    setCompletedCredits(initialMap);
    setTotalCredits(0);
  }, [requirementsData, trackItems]);

  if (!requirementsData) {
    return (
      <div className="card">
        <h2 className="card-title">
          <span>📝</span> 2. 요건 확인 및 학점 입력
        </h2>
        <div className="empty-state">
          학적 조건을 먼저 선택한 후 [요건 조회하기]를 눌러주세요.
        </div>
      </div>
    );
  }

  const handleInputChange = (code, value) => {
    const num = Number(value);
    setCompletedCredits((prev) => ({
      ...prev,
      [code]: Number.isNaN(num) ? 0 : Math.max(0, num),
    }));
  };

  const handleCheck = async () => {
    if (!condition) return;

    setIsChecking(true);
    onError?.('');

    const payload = {
      year: condition.year,
      college: condition.college,
      department: condition.department || '',
      track: condition.track || 'NONE',
      completed: completedCredits,
      totalCredits: Number(totalCredits),
    };

    try {
      const result = await graduationApi.checkGraduation(payload);
      onCheckSuccess?.(result);
    } catch (err) {
      onError?.(err.message || '졸업요건 판정에 실패했습니다.');
    } finally {
      setIsChecking(false);
    }
  };

  const baseFields = requirementsData.inputFields || [];
  const referenceItems = requirementsData.referenceItems || [];

  return (
    <div className="card">
      <h2 className="card-title">
        <span>📝</span> 2. 요건 확인 및 학점 입력
      </h2>

      {/* 기본 요건 항목 */}
      <div className="form-group">
        <span className="form-label">기본 이수 영역</span>
        {baseFields.map((field) => (
          <div key={field.code} className="credit-input-row">
            <div className="credit-meta">
              <span className="credit-name">{field.label}</span>
              <span className="credit-guide"> (기준: {field.required}학점)</span>
            </div>
            <input
              type="number"
              min="0"
              className="input-control credit-field"
              value={completedCredits[field.code] ?? 0}
              onChange={(e) => handleInputChange(field.code, e.target.value)}
            />
          </div>
        ))}
      </div>

      {/* 이수 유형 추가 항목 */}
      {trackItems && trackItems.length > 0 && (
        <div className="form-group" style={{ marginTop: '16px' }}>
          <span className="form-label">선택 유형 영역</span>
          {trackItems.map((track) => (
            <div key={track.code} className="credit-input-row">
              <div className="credit-meta">
                <span className="credit-name">{track.label}</span>
                <span className="credit-guide"> (기준: {track.required}학점)</span>
              </div>
              <input
                type="number"
                min="0"
                className="input-control credit-field"
                value={completedCredits[track.code] ?? 0}
                onChange={(e) => handleInputChange(track.code, e.target.value)}
              />
            </div>
          ))}
        </div>
      )}

      {/* 총 취득 학점 */}
      <div className="form-group" style={{ marginTop: '16px' }}>
        <div className="credit-input-row" style={{ borderBottom: 'none' }}>
          <div className="credit-meta">
            <span className="credit-name" style={{ fontSize: '15px' }}>
              총 이수 학점
            </span>
            <span className="credit-guide">
              {' '}
              (기준: {requirementsData.totalCredits}학점)
            </span>
          </div>
          <input
            type="number"
            min="0"
            className="input-control credit-field"
            value={totalCredits}
            onChange={(e) => setTotalCredits(Math.max(0, Number(e.target.value)))}
          />
        </div>
      </div>

      {/* 참고용 항목 (판정 제외) */}
      {referenceItems.length > 0 && (
        <div style={{ marginTop: '14px', fontSize: '12px', color: 'var(--text-muted)' }}>
          * 참고 항목: {referenceItems.map((r) => `${r.label} ${r.credits}학점`).join(', ')}
        </div>
      )}

      {/* 근거 문서 정보 */}
      {requirementsData.source && (
        <div className="source-footnote">
          출처: {requirementsData.source.title}
          {requirementsData.source.page ? ` (p.${requirementsData.source.page})` : ''}
        </div>
      )}

      <button
        type="button"
        className="btn btn-primary"
        onClick={handleCheck}
        disabled={isChecking}
        style={{ marginTop: '18px' }}
      >
        {isChecking ? '판정 중...' : '졸업 요건 판정하기'}
      </button>
    </div>
  );
}