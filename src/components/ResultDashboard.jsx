import React from 'react';

export default function ResultDashboard({ checkResult }) {
  if (!checkResult) {
    return (
      <div className="card">
        <h2 className="card-title">
          <span>📊</span> 3. 졸업 요건 판정 결과
        </h2>
        <div className="empty-state">
          학점을 입력하고 [졸업 요건 판정하기] 버튼을 눌러주세요.
        </div>
      </div>
    );
  }

  const { overallMet, results, total, track, notice } = checkResult;

  return (
    <div className="card">
      <h2 className="card-title">
        <span>📊</span> 3. 졸업 요건 판정 결과
      </h2>

      {/* 종합 판정 결과 배너 */}
      <div className={`summary-banner ${overallMet ? 'banner-met' : 'banner-unmet'}`}>
        <span>{overallMet ? '🎉 전체 졸업 요건 충족' : '⚠️ 일부 요건 미충족'}</span>
        <span style={{ fontSize: '13px', fontWeight: 500 }}>
          {overallMet ? '축하합니다!' : `총 부족 학점: ${total?.shortage ?? 0}학점`}
        </span>
      </div>

      {/* 영역별 세부 판정 결과 표 */}
      <table className="result-table">
        <thead>
          <tr>
            <th>영역명</th>
            <th>기준</th>
            <th>취득</th>
            <th>부족</th>
            <th>상태</th>
          </tr>
        </thead>
        <tbody>
          {(results || []).map((r) => (
            <tr key={r.code}>
              <td>
                <b>{r.label}</b>
              </td>
              <td>{r.required}</td>
              <td>{r.completed}</td>
              <td>{r.shortage}</td>
              <td className={r.met ? 'status-met' : 'status-unmet'}>
                {r.met ? '충족' : '미충족'}
              </td>
            </tr>
          ))}

          {/* 총 이수 학점 행 */}
          {total && (
            <tr style={{ background: '#faf5ff', fontWeight: 700 }}>
              <td>총 이수 학점</td>
              <td>{total.required}</td>
              <td>{total.completed}</td>
              <td>{total.shortage}</td>
              <td className={total.met ? 'status-met' : 'status-unmet'}>
                {total.met ? '충족' : '미충족'}
              </td>
            </tr>
          )}
        </tbody>
      </table>

      {/* 반영된 이수 유형 정보 */}
      <div style={{ marginTop: '12px', fontSize: '12px', color: 'var(--text-muted)' }}>
        반영된 이수 유형: <b>{track || '선택 안함'}</b>
      </div>

      {/* 유의사항 안내 문구 */}
      {notice && (
        <div style={{ marginTop: '8px', fontSize: '12px', color: 'var(--text-muted)' }}>
          * {notice}
        </div>
      )}
    </div>
  );
}