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

  return (
    <div className="card" style={{ marginTop: '20px' }}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '16px',
        }}
      >
        <h2 style={{ fontSize: '18px', fontWeight: 'bold' }}>
          2. 취득 학점 입력
        </h2>
        <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
          {condition?.department || requirementsData.college} (총 {requirementsData.totalCredits}학점 기준)
        </span>
      </div>

      <form onSubmit={handleSubmit}>
        <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: '12px' }}>
          <thead>
            <tr
              style={{
                borderBottom: '2px solid var(--border)',
                textAlign: 'left',
                fontSize: '13px',
                color: 'var(--text-muted)',
              }}
            >
              <th style={{ padding: '8px' }}>구분 항목</th>
              <th style={{ padding: '8px', textAlign: 'center' }}>기준 학점</th>
              <th style={{ padding: '8px', textAlign: 'right' }}>취득 학점 입력</th>
            </tr>
          </thead>
          <tbody>
            {allInputFields.map((field) => (
              <tr key={field.code} style={{ borderBottom: '1px solid var(--border)' }}>
                <td style={{ padding: '10px 8px', fontSize: '14px', fontWeight: '500' }}>
                  {field.label}
                </td>
                <td
                  style={{
                    padding: '10px 8px',
                    textAlign: 'center',
                    fontSize: '14px',
                    color: 'var(--text-muted)',
                  }}
                >
                  {field.required}학점
                </td>
                <td style={{ padding: '10px 8px', textAlign: 'right' }}>
                  <input
                    type="number"
                    min="0"
                    placeholder="0"
                    value={completed[field.code] ?? ''}
                    onChange={(e) => handleCreditChange(field.code, e.target.value)}
                    onFocus={(e) => e.target.select()}
                    style={{
                      width: '80px',
                      padding: '8px',
                      textAlign: 'right',
                      borderRadius: '6px',
                      border: '1px solid var(--border)',
                      fontSize: '14px',
                    }}
                  />
                </td>
              </tr>
            ))}

            {/* 기타 학점 입력행 (일반교양, 일반선택 등) */}
            <tr style={{ borderBottom: '1px solid var(--border)' }}>
              <td style={{ padding: '10px 8px', fontSize: '14px', fontWeight: '500' }}>
                <div>기타 학점</div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '2px' }}>
                  일반교양 · 일반선택 등
                </div>
              </td>
              <td
                style={{
                  padding: '10px 8px',
                  textAlign: 'center',
                  fontSize: '13px',
                  color: 'var(--text-muted)',
                }}
              >
                -
              </td>
              <td style={{ padding: '10px 8px', textAlign: 'right' }}>
                <input
                  type="number"
                  min="0"
                  placeholder="0"
                  value={otherCredits}
                  onChange={(e) => handleOtherCreditsChange(e.target.value)}
                  onFocus={(e) => e.target.select()}
                  style={{
                    width: '80px',
                    padding: '8px',
                    textAlign: 'right',
                    borderRadius: '6px',
                    border: '1px solid var(--border)',
                    fontSize: '14px',
                  }}
                />
              </td>
            </tr>

            {/* 자동 산출된 총 취득 학점 표시행 */}
            <tr style={{ background: '#FAF5FF', borderTop: '2px solid var(--primary-light)' }}>
              <td
                style={{
                  padding: '12px 8px',
                  fontSize: '14px',
                  fontWeight: 'bold',
                  color: 'var(--primary)',
                }}
              >
                총 취득 학점
              </td>
              <td
                style={{
                  padding: '12px 8px',
                  textAlign: 'center',
                  fontSize: '14px',
                  fontWeight: 'bold',
                  color: 'var(--primary)',
                }}
              >
                {requirementsData.totalCredits}학점
              </td>
              <td
                style={{
                  padding: '12px 8px',
                  textAlign: 'right',
                  fontSize: '16px',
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
            marginBottom: '16px',
            fontSize: '12px',
            color: 'var(--text-muted)',
            lineHeight: 1.5,
          }}
        >
          ※ 위 세부 항목에 포함되지 않는 일반교양·일반선택 이수 학점을 <b>기타 학점</b>에 입력하면 총 취득 학점이 자동 계산됩니다. (중복 인정 학점이 있는 경우 총 취득 학점에는 한 번만 반영되도록 입력해 주세요.)
        </div>

        {/* 참고용 항목 */}
        {requirementsData.referenceItems?.length > 0 && (
          <div
            style={{
              marginBottom: '20px',
              padding: '12px',
              background: '#F8F9FA',
              borderRadius: '8px',
              fontSize: '12px',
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
          style={{ width: '100%', padding: '12px', fontSize: '15px' }}
        >
          {loading ? '판정 중...' : '졸업 요건 판정하기'}
        </button>
      </form>
    </div>
  );
}