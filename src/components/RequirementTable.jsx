import React, { useState } from 'react';
import { graduationApi } from '../api/graduationApi';

export default function RequirementTable({
  requirementsData,
  trackItems = [],
  condition,
  onCheckSuccess,
  onError,
}) {
  const [completed, setCompleted] = useState({});
  const [otherCredits, setOtherCredits] = useState('');
  const [loading, setLoading] = useState(false);

  if (!requirementsData) return null;

  const commonFields = requirementsData.inputFields || [];
  const allInputFields = [...commonFields, ...trackItems];

  // 세부 항목 학점 합계 + 기타 학점 = 총 취득 학점 자동 계산
  const itemsSum = allInputFields.reduce((sum, field) => {
    const val = completed[field.code];
    return sum + (val === '' || val === undefined ? 0 : Number(val));
  }, 0);

  const numericOtherCredits =
    otherCredits === '' || otherCredits === undefined ? 0 : Number(otherCredits);

  const calculatedTotalCredits = itemsSum + numericOtherCredits;

  const handleCreditChange = (code, val) => {
    if (val === '') {
      setCompleted((prev) => ({ ...prev, [code]: '' }));
      return;
    }
    const num = Number(val);
    if (!isNaN(num) && num >= 0) {
      setCompleted((prev) => ({ ...prev, [code]: num }));
    }
  };

  const handleOtherCreditsChange = (val) => {
    if (val === '') {
      setOtherCredits('');
      return;
    }
    const num = Number(val);
    if (!isNaN(num) && num >= 0) {
      setOtherCredits(num);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    if (onError) onError('');

    try {
      const sanitizedCompleted = {};
      allInputFields.forEach((f) => {
        const val = completed[f.code];
        sanitizedCompleted[f.code] = val === '' || val === undefined ? 0 : Number(val);
      });

      const deptValue =
        condition?.department !== undefined
          ? condition.department
          : requirementsData.department || '';

      const payload = {
        year: Number(condition?.year || requirementsData.year),
        college: condition?.college || requirementsData.college,
        department: deptValue,
        track: condition?.track || 'NONE',
        completed: sanitizedCompleted,
        totalCredits: calculatedTotalCredits,
      };

      const result = await graduationApi.checkGraduation(payload);
      onCheckSuccess(result);
    } catch (err) {
      if (onError) onError(err.message || '판정 요청 중 오류가 발생했습니다.');
    } finally {
      setLoading(false);
    }
  };

  const trackTitle = condition?.trackLabel || '선택 이수 유형';

  return (
    <div className="card credit-card-wide">
      <div className="form-card-header">
        <div className="credit-header-row">
          <h2 className="form-card-title">이수 학점 입력</h2>
          <span className="credit-dept-badge">
            {condition?.department || requirementsData.college} · 총{' '}
            {requirementsData.totalCredits}학점 기준
          </span>
        </div>
        <p className="form-card-subtitle">정확한 판정을 위해 정보를 입력해 주세요.</p>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="credit-columns">
          {/* 왼쪽 열: 공통 항목 + 기타 학점 */}
          <div className="credit-col">
            <h3 className="credit-section-title">공통</h3>

            <div className="credit-field-list">
              {commonFields.map((field) => (
                <div key={field.code} className="credit-field-row">
                  <div className="credit-field-label-wrap">
                    <span className="credit-field-label">{field.label}</span>
                    <span className="credit-field-sub">기준 {field.required}학점</span>
                  </div>
                  <div className="credit-input-group">
                    <input
                      type="number"
                      min="0"
                      placeholder="0"
                      value={completed[field.code] ?? ''}
                      onChange={(e) => handleCreditChange(field.code, e.target.value)}
                      onFocus={(e) => e.target.select()}
                      className="credit-input"
                    />
                    <span className="credit-unit">학점</span>
                  </div>
                </div>
              ))}

              {/* 기타 학점 */}
              <div className="credit-field-row">
                <div className="credit-field-label-wrap">
                  <span className="credit-field-label">기타 학점</span>
                  <span className="credit-field-sub">일반교양 · 일반선택 등</span>
                </div>
                <div className="credit-input-group">
                  <input
                    type="number"
                    min="0"
                    placeholder="0"
                    value={otherCredits}
                    onChange={(e) => handleOtherCreditsChange(e.target.value)}
                    onFocus={(e) => e.target.select()}
                    className="credit-input"
                  />
                  <span className="credit-unit">학점</span>
                </div>
              </div>
            </div>
          </div>

          {/* 오른쪽 열: 이수 유형별 항목 + 총 취득 학점 + 판정 버튼 */}
          <div className="credit-col credit-col-right">
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <h3 className="credit-section-title">{trackTitle}</h3>

              {trackItems.length > 0 ? (
                <div className="credit-field-list">
                  {trackItems.map((field) => (
                    <div key={field.code} className="credit-field-row">
                      <div className="credit-field-label-wrap">
                        <span className="credit-field-label">{field.label}</span>
                        <span className="credit-field-sub">기준 {field.required}학점</span>
                      </div>
                      <div className="credit-input-group">
                        <input
                          type="number"
                          min="0"
                          placeholder="0"
                          value={completed[field.code] ?? ''}
                          onChange={(e) => handleCreditChange(field.code, e.target.value)}
                          onFocus={(e) => e.target.select()}
                          className="credit-input"
                        />
                        <span className="credit-unit">학점</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="credit-ref-box">
                  선택한 이수 유형의 추가 입력 항목이 없습니다.
                </div>
              )}

              {/* 자동 합산된 총 취득 학점 */}
              <div className="credit-summary-box">
                <span className="credit-summary-label">총 취득 학점 (자동 합산)</span>
                <span className="credit-summary-value">
                  {calculatedTotalCredits} / {requirementsData.totalCredits}학점
                </span>
              </div>

              {requirementsData.referenceItems?.length > 0 && (
                <div className="credit-ref-box">
                  <strong>참고 항목:</strong>{' '}
                  {requirementsData.referenceItems
                    .map((ref) => `${ref.label} (${ref.credits}학점)`)
                    .join(' · ')}
                </div>
              )}

              <p className="credit-notice-text">
                ※ 일반교양·일반선택 학점을 <b>기타 학점</b>에 입력하면 총 학점이 자동
                합산됩니다. (중복 인정 학점은 총 학점에 1회만 반영)
              </p>
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ marginTop: '20px', padding: '10px 16px' }}
            >
              {loading ? '판정 중...' : '판정하기'}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}