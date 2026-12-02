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

  const allInputFields = [
    ...(requirementsData.inputFields || []),
    ...trackItems,
  ];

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

  const inputStyle = {
    width: '72px',
    padding: '6px 8px',
    textAlign: 'right',
    borderRadius: '6px',
    border: '1px solid var(--border)',
    fontSize: '14px',
  };

  return (
    <div className="card">
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '8px',
          marginBottom: '10px',
        }}
      >
        <h2 style={{ fontSize: '16px', fontWeight: 'bold', margin: 0 }}>
          2. 취득 학점 입력
        </h2>
        <span style={{ fontSize: '12px', color: 'var(--text-muted)', textAlign: 'right' }}>
          {condition?.department || requirementsData.college} (총 {requirementsData.totalCredits}학점)
        </span>
      </div>

      <form onSubmit={handleSubmit}>
        <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: '10px' }}>
          <thead>
            <tr
              style={{
                borderBottom: '2px solid var(--border)',
                textAlign: 'left',
                fontSize: '12px',
                color: 'var(--text-muted)',
              }}
            >
              <th style={{ padding: '6px 4px' }}>구분 항목</th>
              <th style={{ padding: '6px 4px', textAlign: 'center' }}>기준</th>
              <th style={{ padding: '6px 4px', textAlign: 'right' }}>취득 학점</th>
            </tr>
          </thead>
          <tbody>
            {allInputFields.map((field) => (
              <tr key={field.code} style={{ borderBottom: '1px solid var(--border)' }}>
                <td style={{ padding: '6px 4px', fontSize: '13.5px', fontWeight: 500 }}>
                  {field.label}
                </td>
                <td
                  style={{
                    padding: '6px 4px',
                    textAlign: 'center',
                    fontSize: '13px',
                    color: 'var(--text-muted)',
                  }}
                >
                  {field.required}학점
                </td>
                <td style={{ padding: '6px 4px', textAlign: 'right' }}>
                  <input
                    type="number"
                    min="0"
                    placeholder="0"
                    value={completed[field.code] ?? ''}
                    onChange={(e) => handleCreditChange(field.code, e.target.value)}
                    onFocus={(e) => e.target.select()}
                    style={inputStyle}
                  />
                </td>
              </tr>
            ))}

            {/* 기타 학점 입력행 (일반교양, 일반선택 등) */}
            <tr style={{ borderBottom: '1px solid var(--border)' }}>
              <td style={{ padding: '6px 4px', fontSize: '13.5px', fontWeight: 500 }}>
                <span>기타 학점</span>
                <span
                  style={{
                    display: 'block',
                    fontSize: '11px',
                    fontWeight: 400,
                    color: 'var(--text-muted)',
                  }}
                >
                  일반교양 · 일반선택 등
                </span>
              </td>
              <td
                style={{
                  padding: '6px 4px',
                  textAlign: 'center',
                  fontSize: '13px',
                  color: 'var(--text-muted)',
                }}
              >
                -
              </td>
              <td style={{ padding: '6px 4px', textAlign: 'right' }}>
                <input
                  type="number"
                  min="0"
                  placeholder="0"
                  value={otherCredits}
                  onChange={(e) => handleOtherCreditsChange(e.target.value)}
                  onFocus={(e) => e.target.select()}
                  style={inputStyle}
                />
              </td>
            </tr>

            {/* 자동 산출된 총 취득 학점 표시행 */}
            <tr style={{ background: '#FAF5FF', borderTop: '2px solid var(--primary-light)' }}>
              <td
                style={{
                  padding: '8px 4px',
                  fontSize: '13.5px',
                  fontWeight: 'bold',
                  color: 'var(--primary)',
                }}
              >
                총 취득 학점 (자동 합산)
              </td>
              <td
                style={{
                  padding: '8px 4px',
                  textAlign: 'center',
                  fontSize: '13.5px',
                  fontWeight: 'bold',
                  color: 'var(--primary)',
                }}
              >
                {requirementsData.totalCredits}학점
              </td>
              <td
                style={{
                  padding: '8px 4px',
                  textAlign: 'right',
                  fontSize: '15px',
                  fontWeight: 'bold',
                  color: 'var(--primary)',
                }}
              >
                {calculatedTotalCredits}학점
              </td>
            </tr>
          </tbody>
        </table>

        {/* 기타 학점 및 중복 인정 안내 문구 */}
        <div
          style={{
            marginBottom: '10px',
            fontSize: '11.5px',
            color: 'var(--text-muted)',
            lineHeight: 1.4,
          }}
        >
          ※ 일반교양·일반선택 학점을 <b>기타 학점</b>에 입력하면 총 학점이 자동 합산됩니다. (중복 인정 학점은 총 학점에 1회만 반영)
        </div>

        {/* 참고용 항목 */}
        {requirementsData.referenceItems?.length > 0 && (
          <div
            style={{
              marginBottom: '12px',
              padding: '8px 10px',
              background: '#F8F9FA',
              borderRadius: '8px',
              fontSize: '11.5px',
              color: 'var(--text-muted)',
            }}
          >
            <strong>📌 참고 항목:</strong>{' '}
            {requirementsData.referenceItems
              .map((ref) => `${ref.label} (${ref.credits}학점)`)
              .join(' · ')}
          </div>
        )}

        <button
          type="submit"
          className="btn btn-primary"
          disabled={loading}
          style={{ width: '100%', padding: '11px', fontSize: '14px' }}
        >
          {loading ? '판정 중...' : '졸업 요건 판정하기'}
        </button>
      </form>
    </div>
  );
}