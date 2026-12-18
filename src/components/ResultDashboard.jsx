import React from 'react';

export default function ResultDashboard({ checkResult, onOpenSources }) {
  if (!checkResult) {
    return (
      <div className="card">
        <h2 className="card-title">졸업 요건 판정 결과</h2>
        <div className="empty-state">
          학점을 입력하고 [판정하기] 버튼을 눌러주세요.
        </div>
      </div>
    );
  }

  const { overallMet, results, total, track, notice } = checkResult;

  const requiredTotal = total?.required || 0;
  const completedTotal = total?.completed || 0;
  const shortageTotal = total?.shortage ?? Math.max(0, requiredTotal - completedTotal);
  const progressPercent =
    requiredTotal > 0
      ? Math.min(100, Number(((completedTotal / requiredTotal) * 100).toFixed(1)))
      : 0;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', width: '100%' }}>
      <div className="result-grid">
        {/* 왼쪽 열: 남은 학점 카드 + 보라색 나의 졸업 학점 카드 */}
        <div className="result-left-col">
          <div className="result-summary-card">
            <div className="result-card-top">
              <h3 className="result-card-heading">졸업까지 남은 학점</h3>
              <span className={`result-status-pill ${overallMet ? 'met' : ''}`}>
                {overallMet ? '🎉 전체 요건 충족' : '⚠️ 일부 요건 미충족'}
              </span>
            </div>

            <div className="result-big-number-row">
              <span className="result-big-number">{shortageTotal}</span>
              <span className="result-big-unit">학점</span>
            </div>
          </div>

          <div className="result-progress-card">
            <h3 className="result-progress-title">나의 졸업 학점</h3>

            <div className="result-progress-numbers">
              <div>
                <span className="result-completed-big">{completedTotal}</span>
                <span className="result-required-sub">/ {requiredTotal} 학점</span>
              </div>
              <span className="result-percent-big">{progressPercent}%</span>
            </div>

            <div className="result-progress-track">
              <div
                className="result-progress-fill"
                style={{ width: `${progressPercent}%` }}
              />
            </div>

            <p className="result-progress-caption">
              전체 졸업 요건의 {progressPercent}%를 채웠어요.
            </p>
          </div>
        </div>

        {/* 오른쪽 열: 졸업 요건 체크리스트 */}
        <div className="result-checklist-card">
          <div>
            <h3 className="result-card-heading" style={{ marginBottom: '20px' }}>
              졸업 요건 체크리스트
            </h3>

            <div className="checklist-items">
              {total && (
                <div className="checklist-row">
                  <div className="checklist-row-left">
                    <span className={`checklist-icon ${total.met ? 'met' : 'unmet'}`}>
                      {total.met ? '✓' : '-'}
                    </span>
                    <div>
                      <div className="checklist-label">총 이수 학점</div>
                      <div className="checklist-sub">
                        {total.completed} / {total.required}학점
                      </div>
                    </div>
                  </div>
                  <span className={`checklist-status ${total.met ? 'met' : 'unmet'}`}>
                    {total.met ? '충족' : `미충족 (-${total.shortage})`}
                  </span>
                </div>
              )}

              {(results || []).map((r) => (
                <div key={r.code} className="checklist-row">
                  <div className="checklist-row-left">
                    <span className={`checklist-icon ${r.met ? 'met' : 'unmet'}`}>
                      {r.met ? '✓' : '-'}
                    </span>
                    <div>
                      <div className="checklist-label">{r.label}</div>
                      <div className="checklist-sub">
                        {r.completed} / {r.required}학점
                      </div>
                    </div>
                  </div>
                  <span className={`checklist-status ${r.met ? 'met' : 'unmet'}`}>
                    {r.met ? '충족' : `미충족 (-${r.shortage})`}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="result-footer-meta">
            <div>
              반영된 이수 유형: <b>{track || '선택 안함'}</b>
            </div>
            {notice && <div>- {notice}</div>}

            {onOpenSources && (
              <button
                type="button"
                className="btn btn-primary"
                onClick={onOpenSources}
                style={{ marginTop: '10px' }}
              >
                공식 요건 문서 모아보기
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}