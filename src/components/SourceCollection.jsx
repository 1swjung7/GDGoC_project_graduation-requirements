import React, { useState, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';

export default function SourceCollection({ condition, onBack }) {
  const [sources, setSources] = useState([]);
  const [activeTab, setActiveTab] = useState('ALL'); // 'ALL' | 'CURRICULUM' | 'REGULATION'
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const selectedYear = condition?.year || '';

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError('');

    graduationApi
      .getSources(selectedYear)
      .then((data) => {
        if (isMounted) {
          setSources(Array.isArray(data) ? data : []);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err.message || '공식 출처 문서를 불러오지 못했습니다.');
        }
      })
      .finally(() => {
        if (isMounted) {
          setIsLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [selectedYear]);

  // 탭별 필터링 ('전체', '교육과정', '학칙')
  const filteredSources = sources.filter((doc) => {
    const title = doc.title || '';
    if (activeTab === 'CURRICULUM') {
      return title.includes('교육과정') || title.includes('졸업가이드');
    }
    if (activeTab === 'REGULATION') {
      return title.includes('학칙') || title.includes('규정') || title.includes('시행세칙');
    }
    return true;
  });

  return (
    <div className="card">
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '16px',
        }}
      >
        <h2 className="card-title" style={{ margin: 0 }}>
          <span>📚</span> 공식 출처 모아보기
        </h2>
        <button
          type="button"
          className="btn"
          onClick={onBack}
          style={{
            width: 'auto',
            padding: '6px 12px',
            fontSize: '12px',
            background: '#f3f4f6',
            color: '#374151',
          }}
        >
          ← 판정 결과로 돌아가기
        </button>
      </div>

      {/* 기준 학번 안내 */}
      <div
        style={{
          fontSize: '13px',
          color: '#6b7280',
          marginBottom: '14px',
          padding: '10px 12px',
          background: '#faf5ff',
          borderRadius: '8px',
        }}
      >
        {selectedYear
          ? `${selectedYear}학번 졸업요건 산출에 적용된 공식 문서 목록입니다.`
          : '전체 학번 기준 공식 졸업요건 문서 목록입니다.'}
      </div>

      {/* 카테고리 필터 탭 (전체 / 교육과정 / 학칙) */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
        {[
          { key: 'ALL', label: '전체' },
          { key: 'CURRICULUM', label: '교육과정' },
          { key: 'REGULATION', label: '학칙' },
        ].map((tab) => {
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              style={{
                padding: '6px 14px',
                borderRadius: '999px',
                border: isActive ? '1px solid #7c3aed' : '1px solid #e5e7eb',
                background: isActive ? '#7c3aed' : '#ffffff',
                color: isActive ? '#ffffff' : '#4b5563',
                fontSize: '13px',
                fontWeight: isActive ? 600 : 400,
                cursor: 'pointer',
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* 로딩 및 에러 처리 */}
      {isLoading && (
        <div className="empty-state">공식 요건 문서를 불러오는 중입니다...</div>
      )}

      {!isLoading && error && <div className="error-box">{error}</div>}

      {!isLoading && !error && filteredSources.length === 0 && (
        <div className="empty-state">해당 분류에 등록된 공식 출처 문서가 없습니다.</div>
      )}

      {/* 출처 문서 카드 리스트 */}
      {!isLoading && !error && filteredSources.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          {filteredSources.map((doc, idx) => (
            <div
              key={`${doc.title}-${idx}`}
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                padding: '14px 16px',
                border: '1px solid #e5e7eb',
                borderRadius: '10px',
                background: '#ffffff',
              }}
            >
              <div>
                <div style={{ fontWeight: 600, fontSize: '14px', color: '#111827' }}>
                  📄 {doc.title}
                </div>
                <div style={{ fontSize: '12px', color: '#6b7280', marginTop: '4px' }}>
                  적용 학번: {doc.yearFrom}학번 ~ {doc.yearTo}학번
                  {doc.page ? ` · 참고 페이지: p.${doc.page}` : ''}
                </div>
              </div>

              {doc.url ? (
                <a
                  href={doc.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  style={{
                    padding: '8px 12px',
                    borderRadius: '8px',
                    background: '#f3e8ff',
                    color: '#7c3aed',
                    fontSize: '12px',
                    fontWeight: 600,
                    textDecoration: 'none',
                    whiteSpace: 'nowrap',
                  }}
                >
                  원문 보기 ↗
                </a>
              ) : (
                <span style={{ fontSize: '12px', color: '#9ca3af' }}>링크 없음</span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}