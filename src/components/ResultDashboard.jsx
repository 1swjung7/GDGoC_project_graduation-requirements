import React from 'react';

export default function ResultDashboard({ checkResult, onOpenSources }) {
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

  // 총 이수 학점 기준 진척률(%) 계산
  const requiredTotal = total?.required || 0;
  const completedTotal = total?.completed || 0;
  const progressPercent =
    requiredTotal > 0 ? Math.min(100, Math.round((completedTotal / requiredTotal) * 100)) : 0;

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

      {/* 총 학점 진척률 프로그레스 바 */}
      <div
        style={{
          marginBottom: '18px',
          padding: '12px 14px',
          background: '#faf5ff',
          borderRadius: '10px',
          border: '1px solid #e9d5ff',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            fontSize: '13px',
            fontWeight: 600,
            marginBottom: '6px',
            color: '#4c1d95',
          }}
        >
          <span>
            전체 이수 진척률 ({completedTotal} / {requiredTotal}학점)
          </span>
          <span>{progressPercent}%</span>
        </div>
        <div
          style={{
            width: '100%',
            height: '10px',
            background: '#e9d5ff',
            borderRadius: '999px',
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              width: `${progressPercent}%`,
              height: '100%',
              background: overallMet ? '#10b981' : '#7c3aed',
              transition: 'width 0.3s ease',
            }}
          />
        </div>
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
          - {notice}
        </div>
      )}

      {/* 공식 요건 문서 모아보기 진입 버튼 */}
      {onOpenSources && (
        <button
          type="button"
          className="btn btn-primary"
          onClick={onOpenSources}
          style={{ marginTop: '18px' }}
        >
          📚 공식 요건 문서 모아보기
        </button>
      )}
    </div>
  );
}