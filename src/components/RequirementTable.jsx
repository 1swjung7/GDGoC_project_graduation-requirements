import React, { useState } from 'react';

export default function RequirementTable({
  requirementsData,
  trackItems = [],
  condition,
  onCheckSuccess,
  onError,
}) {
  const [completed, setCompleted] = useState({});
  const [totalCredits, setTotalCredits] = useState('');
  const [loading, setLoading] = useState(false);

  if (!requirementsData) return null;

  const allInputFields = [
    ...(requirementsData.inputFields || []),
    ...trackItems,
  ];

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

  const handleTotalChange = (val) => {
    if (val === '') {
      setTotalCredits('');
      return;
    }
    const num = Number(val);
    if (!isNaN(num) && num >= 0) {
      setTotalCredits(num);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      const sanitizedCompleted = {};
      allInputFields.forEach((f) => {
        const val = completed[f.code];
        sanitizedCompleted[f.code] = val === '' || val === undefined ? 0 : Number(val);
      });

      const payload = {
        year: Number(condition?.year || requirementsData.year),
        college: condition?.college || requirementsData.college,
        department: condition?.department || requirementsData.department,
        track: condition?.track || 'NONE',
        completed: sanitizedCompleted,
        totalCredits: totalCredits === '' ? 0 : Number(totalCredits),
      };

      // graduationApi 호출
      const { graduationApi } = await import('../api/graduationApi');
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
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
        <h2 style={{ fontSize: '18px', fontWeight: 'bold' }}>
          2. 취득 학점 입력
        </h2>
        <span style={{ fontSize: '13px', color: 'var(--text-muted)' }}>
          {condition?.department || requirementsData.department} (총 {requirementsData.totalCredits}학점 기준)
        </span>
      </div>

      <form onSubmit={handleSubmit}>
        <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: '20px' }}>
          <thead>
            <tr style={{ borderBottom: '2px solid var(--border)', textAlign: 'left', fontSize: '13px', color: 'var(--text-muted)' }}>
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
                <td style={{ padding: '10px 8px', textAlign: 'center', fontSize: '14px', color: 'var(--text-muted)' }}>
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

            {/* 총 취득 학점 입력행 */}
            <tr style={{ background: '#FAF5FF', borderTop: '2px solid var(--primary-light)' }}>
              <td style={{ padding: '12px 8px', fontSize: '14px', fontWeight: 'bold', color: 'var(--primary)' }}>
                총 취득 학점
              </td>
              <td style={{ padding: '12px 8px', textAlign: 'center', fontSize: '14px', fontWeight: 'bold', color: 'var(--primary)' }}>
                {requirementsData.totalCredits}학점
              </td>
              <td style={{ padding: '12px 8px', textAlign: 'right' }}>
                <input
                  type="number"
                  min="0"
                  placeholder="0"
                  value={totalCredits}
                  onChange={(e) => handleTotalChange(e.target.value)}
                  onFocus={(e) => e.target.select()}
                  style={{
                    width: '80px',
                    padding: '8px',
                    textAlign: 'right',
                    borderRadius: '6px',
                    border: '2px solid var(--primary)',
                    fontSize: '14px',
                    fontWeight: 'bold',
                  }}
                />
              </td>
            </tr>
          </tbody>
        </table>

        {/* 참고용 항목 */}
        {requirementsData.referenceItems?.length > 0 && (
          <div style={{ marginBottom: '20px', padding: '12px', background: '#F8F9FA', borderRadius: '8px', fontSize: '12px', color: 'var(--text-muted)' }}>
            <strong>📌 참고 항목:</strong>{' '}
            {requirementsData.referenceItems.map((ref) => `${ref.label} (${ref.credits}학점)`).join(' · ')}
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