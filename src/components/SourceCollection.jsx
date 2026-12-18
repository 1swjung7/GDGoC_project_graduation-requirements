import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { graduationApi } from '../api/graduationApi';
import fileBlankImg from '../assets/file-blank.png';
import externalLinkImg from '../assets/external-link.png';
import starImg from '../assets/star.png';
import starFilledImg from '../assets/star-filled.png';

// 문서 제목/연도에 맞는 로컬 이미지 경로 매핑 (public/docs/ 폴더 기준)
function resolveLocalImage(doc) {
  const title = doc?.title || '';
  const yearFrom = Number(doc?.yearFrom);
  const yearTo = Number(doc?.yearTo);

  if (title.includes('2025') || yearFrom === 2025) return '/docs/2025.png';
  if (title.includes('2024') || yearFrom === 2024) return '/docs/2024.png';
  if (title.includes('2023') || yearFrom === 2023) return '/docs/2023.png';
  if (
    title.includes('2021') ||
    title.includes('2022') ||
    yearFrom === 2021 ||
    yearFrom === 2022 ||
    yearTo === 2022
  ) {
    return '/docs/2021-2022.png';
  }
  return null;
}

function normalizeAndSortSources(rawList, selectedYear) {
  const seen = new Set();
  const list = [];

  (rawList || []).forEach((doc) => {
    if (!doc) return;
    const normalized = {
      ...doc,
      imageUrl: resolveLocalImage(doc),
    };
    const key = `${normalized.title || ''}|${normalized.yearFrom || ''}|${normalized.yearTo || ''}|${normalized.page ?? ''}`;
    if (!seen.has(key)) {
      seen.add(key);
      list.push(normalized);
    }
  });

  // 백엔드가 2021~2022를 하나로 묶어 내려주는 경우 2022학년도 항목 별도 보완
  const has2022Entry = list.some(
    (doc) =>
      (doc.title || '').includes('2022') ||
      (Number(doc.yearFrom) === 2022 && Number(doc.yearTo) === 2022)
  );
  const base2021Doc = list.find(
    (doc) => Number(doc.yearFrom) <= 2022 && Number(doc.yearTo) >= 2022
  );

  if (!has2022Entry && base2021Doc && (selectedYear === 'ALL' || selectedYear === '2022')) {
    const doc2022 = {
      ...base2021Doc,
      title: '2022학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)',
      yearFrom: 2022,
      yearTo: 2022,
    };
    doc2022.imageUrl = resolveLocalImage(doc2022);
    list.push(doc2022);
  }

  // 최신 학년도 순(2025 -> 2024 -> 2023 -> 2022 -> 2021) 정렬
  return list.sort((a, b) => {
    const yearDiff = Number(b.yearFrom || 0) - Number(a.yearFrom || 0);
    if (yearDiff !== 0) return yearDiff;
    return String(a.title || '').localeCompare(String(b.title || ''));
  });
}

export default function SourceCollection({ condition, onBack }) {
  const [years, setYears] = useState([]);
  const [selectedYear, setSelectedYear] = useState(() =>
    condition?.year ? String(condition.year) : 'ALL'
  );
  const [sources, setSources] = useState([]);
  const [activeTab, setActiveTab] = useState('ALL');
  const [searchInput, setSearchInput] = useState('');
  const [appliedKeyword, setAppliedKeyword] = useState('');
  const [previewDoc, setPreviewDoc] = useState(null);
  const [imageLoadError, setImageLoadError] = useState(false);

  const [bookmarks, setBookmarks] = useState(() => {
    try {
      const saved = localStorage.getItem('grandly_bookmarked_sources');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (condition?.year) {
      setSelectedYear(String(condition.year));
    } else {
      setSelectedYear('ALL');
    }
  }, [condition?.year]);

  useEffect(() => {
    let isMounted = true;
    graduationApi
      .getYears()
      .then((data) => {
        if (isMounted && Array.isArray(data)) {
          const sorted = [...data].sort((a, b) => Number(b) - Number(a));
          setYears(sorted);
        }
      })
      .catch(() => {});

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    let isMounted = true;

    const fetchSources = async () => {
      setIsLoading(true);
      setError('');

      try {
        if (selectedYear === 'ALL') {
          const targetYears =
            years.length > 0 ? years : await graduationApi.getYears();

          if (!Array.isArray(targetYears) || targetYears.length === 0) {
            if (isMounted) setSources([]);
            return;
          }

          const results = await Promise.all(
            targetYears.map((y) => graduationApi.getSources(y))
          );

          const normalized = normalizeAndSortSources(results.flat(), 'ALL');
          if (isMounted) setSources(normalized);
        } else {
          const data = await graduationApi.getSources(selectedYear);
          const normalized = normalizeAndSortSources(
            Array.isArray(data) ? data : [],
            selectedYear
          );
          if (isMounted) setSources(normalized);
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || '공식 출처 문서를 불러오지 못했습니다.');
        }
      } finally {
        if (isMounted) setIsLoading(false);
      }
    };

    fetchSources();

    return () => {
      isMounted = false;
    };
  }, [selectedYear, years]);

  const toggleBookmark = (title) => {
    setBookmarks((prev) => {
      const next = prev.includes(title)
        ? prev.filter((item) => item !== title)
        : [...prev, title];
      try {
        localStorage.setItem('grandly_bookmarked_sources', JSON.stringify(next));
      } catch {
        // ignore storage error
      }
      return next;
    });
  };

  const getCategory = (doc) => {
    const title = doc.title || '';
    if (title.includes('교육과정') || title.includes('교육 과정')) return 'CURRICULUM';
    if (title.includes('학칙') || title.includes('규정') || title.includes('시행세칙')) {
      return 'REGULATION';
    }
    return 'GRADUATION';
  };

  const filteredSources = sources.filter((doc) => {
    const title = doc.title || '';
    const matchesKeyword =
      !appliedKeyword ||
      title.toLowerCase().includes(appliedKeyword.trim().toLowerCase());

    if (!matchesKeyword) return false;

    if (activeTab === 'BOOKMARK') return bookmarks.includes(title);
    if (activeTab === 'ALL') return true;
    return getCategory(doc) === activeTab;
  });

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setAppliedKeyword(searchInput);
  };

  const handleOpenPreview = (doc) => {
    setImageLoadError(false);
    setPreviewDoc(doc);
  };

  const countByTab = {
    ALL: sources.length,
    GRADUATION: sources.filter((d) => getCategory(d) === 'GRADUATION').length,
    CURRICULUM: sources.filter((d) => getCategory(d) === 'CURRICULUM').length,
    REGULATION: sources.filter((d) => getCategory(d) === 'REGULATION').length,
    BOOKMARK: sources.filter((d) => bookmarks.includes(d.title || '')).length,
  };

  return (
    <div className="source-layout">
      {/* 좌측: 공식 사이트 바로가기 */}
      <aside className="source-sidebar-card">
        <h3 className="source-sidebar-title">공식 사이트 바로가기</h3>

        <a
          href="https://www.sungshin.ac.kr"
          target="_blank"
          rel="noopener noreferrer"
          className="official-link-row"
        >
          <span>학교 홈페이지</span>
          <img src={externalLinkImg} alt="외부 링크" className="official-link-icon" />
        </a>

        <a
          href="https://www.sungshin.ac.kr/generaledu"
          target="_blank"
          rel="noopener noreferrer"
          className="official-link-row"
        >
          <span>교양 안내 (창의융합대학)</span>
          <img src={externalLinkImg} alt="외부 링크" className="official-link-icon" />
        </a>

        <a
          href="https://www.sungshin.ac.kr/sites/teaching"
          target="_blank"
          rel="noopener noreferrer"
          className="official-link-row"
        >
          <span>교직과정 홈페이지</span>
          <img src={externalLinkImg} alt="외부 링크" className="official-link-icon" />
        </a>

        {onBack && (
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onBack}
            style={{ marginTop: '8px' }}
          >
            ← 이전 화면으로
          </button>
        )}
      </aside>

      {/* 우측: 학번 필터 + 검색 + 탭 + 자료 목록 */}
      <section className="source-main-card">
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '12px',
            flexWrap: 'wrap',
          }}
        >
          <span style={{ fontSize: '14px', fontWeight: 700, color: '#17191a' }}>
            기준 입학년도
          </span>
          <select
            aria-label="기준 입학년도 선택"
            value={selectedYear}
            onChange={(e) => setSelectedYear(e.target.value)}
            className="condition-select"
            style={{ maxWidth: '180px' }}
          >
            <option value="ALL">전체 학번</option>
            {years.map((y) => (
              <option key={y} value={String(y)}>
                {y}학번
              </option>
            ))}
          </select>
        </div>

        <form className="source-search-bar" onSubmit={handleSearchSubmit}>
          <div className="source-search-input-wrap">
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#8c9499"
              strokeWidth="2"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="8" />
              <path d="M21 21l-4.35-4.35" />
            </svg>
            <input
              type="text"
              placeholder="자료명이나 키워드를 검색해 보세요."
              value={searchInput}
              onChange={(e) => {
                setSearchInput(e.target.value);
                if (e.target.value === '') setAppliedKeyword('');
              }}
            />
          </div>
          <button type="submit" className="btn btn-primary source-search-btn">
            검색
          </button>
        </form>

        <div className="source-tabs" role="tablist">
          {[
            { key: 'ALL', label: '전체' },
            { key: 'GRADUATION', label: '졸업 요건' },
            { key: 'CURRICULUM', label: '교육 과정' },
            { key: 'REGULATION', label: '학사 규정' },
            { key: 'BOOKMARK', label: '즐겨찾기' },
          ].map((tab) => (
            <button
              key={tab.key}
              type="button"
              role="tab"
              aria-selected={activeTab === tab.key}
              className={`source-tab-btn ${activeTab === tab.key ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.key)}
            >
              <span>{tab.label}</span>
              <span>{countByTab[tab.key]}</span>
            </button>
          ))}
        </div>

        {isLoading && (
          <div className="empty-state">공식 요건 문서를 불러오는 중입니다...</div>
        )}

        {!isLoading && error && <div className="error-box">{error}</div>}

        {!isLoading && !error && filteredSources.length === 0 && (
          <div className="empty-state">해당 조건에 맞는 공식 출처 문서가 없습니다.</div>
        )}

        {!isLoading && !error && filteredSources.length > 0 && (
          <div className="source-doc-list">
            {filteredSources.map((doc, idx) => {
              const title = doc.title || '';
              const isBookmarked = bookmarks.includes(title);
              const canOpen = Boolean(doc.imageUrl || doc.url);

              return (
                <div key={`${title}-${idx}`} className="source-doc-row">
                  <div className="source-doc-left">
                    <div className="source-doc-icon-box">
                      <img src={fileBlankImg} alt="" />
                    </div>
                    <div>
                      <div className="source-doc-title">{title}</div>
                      {doc.page && (
                        <div className="source-doc-meta">p.{doc.page}</div>
                      )}
                    </div>
                  </div>

                  <div className="source-doc-actions">
                    {canOpen ? (
                      <button
                        type="button"
                        className="source-view-btn"
                        onClick={() => handleOpenPreview(doc)}
                      >
                        <span>원문 보기</span>
                        <img
                          src={externalLinkImg}
                          alt=""
                          style={{ width: '14px', height: '14px' }}
                        />
                      </button>
                    ) : (
                      <span style={{ fontSize: '12px', color: '#8c9499' }}>
                        자료 없음
                      </span>
                    )}

                    <button
                      type="button"
                      className="source-star-btn"
                      onClick={() => toggleBookmark(title)}
                      aria-label="즐겨찾기"
                    >
                      <img
                        src={isBookmarked ? starFilledImg : starImg}
                        alt={isBookmarked ? '즐겨찾기됨' : '즐겨찾기'}
                      />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* 원문 이미지 미리보기 모달 (항상 화면 정중앙 플로팅) */}
      {previewDoc &&
        createPortal(
          <div
            className="source-preview-backdrop"
            onClick={() => setPreviewDoc(null)}
            role="dialog"
            aria-modal="true"
            aria-label="원문 미리보기"
          >
            <div
              className="source-preview-modal"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="source-preview-header">
                <div>
                  <h4 className="source-preview-title">{previewDoc.title}</h4>
                  {previewDoc.page && (
                    <span className="source-preview-meta">
                      p.{previewDoc.page}
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  className="source-preview-close"
                  onClick={() => setPreviewDoc(null)}
                  aria-label="닫기"
                >
                  ✕
                </button>
              </div>

              <div className="source-preview-body">
                {previewDoc.imageUrl && !imageLoadError ? (
                  <img
                    src={previewDoc.imageUrl}
                    alt={previewDoc.title}
                    className="source-preview-image"
                    onError={() => setImageLoadError(true)}
                  />
                ) : (
                  <div className="empty-state" style={{ padding: '40px 20px' }}>
                    표시할 이미지 파일({previewDoc.imageUrl || '미등록'})이 아직 등록되지 않았습니다.
                    <br />
                    <code>public/docs/</code> 폴더에 해당 이미지를 추가해 주세요.
                  </div>
                )}
              </div>

              {previewDoc.url && (
                <div className="source-preview-footer">
                  <a
                    href={previewDoc.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-secondary"
                    style={{ width: 'auto' }}
                  >
                    외부 원문 링크 열기 ↗
                  </a>
                </div>
              )}
            </div>
          </div>,
          document.body
        )}
    </div>
  );
}