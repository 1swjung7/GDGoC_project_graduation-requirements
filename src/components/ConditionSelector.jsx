import React, { useState, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';

export default function ConditionSelector({ onRequirementsLoaded, onError }) {
  const [years, setYears] = useState([]);
  const [colleges, setColleges] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [tracks, setTracks] = useState([]);

  // 모든 선택값의 기본값을 빈 문자열('')로 두어 '-- 선택 --'이 먼저 보이도록 설정
  const [selectedYear, setSelectedYear] = useState('');
  const [selectedCollege, setSelectedCollege] = useState('');
  const [hasDepartments, setHasDepartments] = useState(true);
  const [selectedDepartment, setSelectedDepartment] = useState('');
  const [selectedTrack, setSelectedTrack] = useState('');
  const [isTracksLoaded, setIsTracksLoaded] = useState(false);

  const [isLoading, setIsLoading] = useState(false);

  // 1. 초기 진입 시 입학년도 목록만 불러오기 (자동 선택 없음)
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
      .catch((err) => {
        if (isMounted && onError) {
          onError(err.message || '입학년도 목록을 불러오지 못했습니다.');
        }
      });

    return () => {
      isMounted = false;
    };
  }, [onError]);

  // 2. 입학년도 변경 시 -> 단과대·학과·이수유형을 모두 초기화
  const handleYearChange = async (e) => {
    const newYear = e.target.value;
    setSelectedYear(newYear);

    setSelectedCollege('');
    setColleges([]);
    setHasDepartments(true);
    setSelectedDepartment('');
    setDepartments([]);
    setSelectedTrack('');
    setTracks([]);
    setIsTracksLoaded(false);
    if (onError) onError('');

    if (!newYear) return;

    try {
      const data = await graduationApi.getColleges(newYear);
      setColleges(Array.isArray(data) ? data : []);
    } catch (err) {
      if (onError) onError(err.message || '단과대 목록을 불러오지 못했습니다.');
    }
  };

  // 3. 단과대 변경 시 -> 학과·이수유형 초기화
  const handleCollegeChange = async (e) => {
    const newCollege = e.target.value;
    setSelectedCollege(newCollege);

    setSelectedDepartment('');
    setDepartments([]);
    setSelectedTrack('');
    setTracks([]);
    setIsTracksLoaded(false);
    if (onError) onError('');

    if (!newCollege) {
      setHasDepartments(true);
      return;
    }

    const collegeObj = colleges.find(
      (c) => (typeof c === 'string' ? c : c.name) === newCollege
    );
    const deptExists =
      typeof collegeObj === 'object' && collegeObj !== null
        ? collegeObj.hasDepartments !== false
        : true;

    setHasDepartments(deptExists);

    try {
      if (deptExists) {
        const deptList = await graduationApi.getDepartments(selectedYear, newCollege);
        setDepartments(Array.isArray(deptList) ? deptList : []);
      } else {
        // 학과가 없는 단과대는 바로 이수 유형 목록 조회
        const trackList = await graduationApi.getTracks(selectedYear, newCollege, '');
        const validTracks = (Array.isArray(trackList) ? trackList : []).filter(
          (t) => t.track !== 'NONE'
        );
        setTracks(validTracks);
        setIsTracksLoaded(true);
        if (validTracks.length === 0) {
          setSelectedTrack('NONE');
        }
      }
    } catch (err) {
      if (onError) onError(err.message || '학과 및 이수 유형을 불러오지 못했습니다.');
    }
  };

  // 4. 학과 변경 시 -> 이수유형 초기화 후 해당 학과의 이수유형 조회
  const handleDepartmentChange = async (e) => {
    const newDept = e.target.value;
    setSelectedDepartment(newDept);
    setSelectedTrack('');
    setTracks([]);
    setIsTracksLoaded(false);
    if (onError) onError('');

    if (!newDept) return;

    try {
      const trackList = await graduationApi.getTracks(
        selectedYear,
        selectedCollege,
        newDept
      );
      const validTracks = (Array.isArray(trackList) ? trackList : []).filter(
        (t) => t.track !== 'NONE'
      );
      setTracks(validTracks);
      setIsTracksLoaded(true);
      if (validTracks.length === 0) {
        setSelectedTrack('NONE');
      }
    } catch (err) {
      if (onError) onError(err.message || '이수 유형 목록을 불러오지 못했습니다.');
    }
  };

  // 5. 졸업요건 조회 실행
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedYear || !selectedCollege) return;
    if (hasDepartments && !selectedDepartment) return;

    const finalTrack = tracks.length === 0 ? 'NONE' : selectedTrack;
    if (!finalTrack) return;

    setIsLoading(true);
    if (onError) onError('');

    const deptParam = hasDepartments ? selectedDepartment : '';

    try {
      const requirements = await graduationApi.getRequirements(
        selectedYear,
        selectedCollege,
        deptParam
      );

      const matchedTrack = tracks.find((t) => t.track === finalTrack);
      const trackItems = matchedTrack?.items || [];

      onRequirementsLoaded({
        requirements,
        trackItems,
        condition: {
          year: Number(selectedYear),
          college: selectedCollege,
          department: deptParam,
          track: finalTrack,
        },
      });
    } catch (err) {
      if (onError) onError(err.message || '졸업요건을 불러오지 못했습니다.');
    } finally {
      setIsLoading(false);
    }
  };

  const isSubmitDisabled =
    isLoading ||
    !selectedYear ||
    !selectedCollege ||
    (hasDepartments && !selectedDepartment) ||
    !isTracksLoaded ||
    (tracks.length > 0 && !selectedTrack);

  const labelStyle = {
    display: 'block',
    fontSize: '13px',
    fontWeight: 600,
    marginBottom: '5px',
    color: '#374151',
  };

  const selectStyle = {
    width: '100%',
    padding: '9px 12px',
    borderRadius: '8px',
    border: '1px solid #d1d5db',
    fontSize: '14px',
    backgroundColor: '#ffffff',
  };

  const placeholderBoxStyle = {
    padding: '9px 12px',
    borderRadius: '8px',
    border: '1px solid #e5e7eb',
    backgroundColor: '#f3f4f6',
    color: '#6b7280',
    fontSize: '13px',
  };

  return (
    <div className="card">
      <h2 className="card-title" style={{ marginBottom: '12px' }}>
        <span>🎯</span> 1. 학적 조건 선택
      </h2>

      <form
        onSubmit={handleSubmit}
        style={{ display: 'flex', flexDirection: 'column', gap: '11px' }}
      >
        {/* 1) 입학년도 */}
        <div>
          <label htmlFor="select-year" style={labelStyle}>
            입학년도 (교육과정 적용연도)
          </label>
          <select
            id="select-year"
            value={selectedYear}
            onChange={handleYearChange}
            style={selectStyle}
          >
            <option value="">-- 입학년도 선택 --</option>
            {years.map((y) => (
              <option key={y} value={y}>
                {y}학번
              </option>
            ))}
          </select>
        </div>

        {/* 2) 단과대학 */}
        <div>
          <label htmlFor="select-college" style={labelStyle}>
            단과대학
          </label>
          <select
            id="select-college"
            value={selectedCollege}
            onChange={handleCollegeChange}
            disabled={!selectedYear}
            style={{
              ...selectStyle,
              backgroundColor: !selectedYear ? '#f3f4f6' : '#ffffff',
            }}
          >
            <option value="">
              {selectedYear ? '-- 단과대학 선택 --' : '입학년도를 먼저 선택하세요'}
            </option>
            {colleges.map((c, idx) => {
              const name = typeof c === 'string' ? c : c.name;
              const isCommon =
                typeof c === 'object' && c !== null && c.hasDepartments === false;
              return (
                <option key={`${name}-${idx}`} value={name}>
                  {isCommon ? `${name} (단과대 공통)` : name}
                </option>
              );
            })}
          </select>
        </div>

        {/* 3) 학과(부) */}
        <div>
          <label htmlFor="select-department" style={labelStyle}>
            학과(부)
          </label>
          <select
            id="select-department"
            value={selectedDepartment}
            onChange={handleDepartmentChange}
            disabled={!selectedCollege || !hasDepartments}
            style={{
              ...selectStyle,
              backgroundColor:
                !selectedCollege || !hasDepartments ? '#f3f4f6' : '#ffffff',
            }}
          >
            <option value="">
              {!selectedCollege
                ? '단과대학을 먼저 선택하세요'
                : !hasDepartments
                ? '해당 없음 (단과대 공통 기준)'
                : '-- 학과(부) 선택 --'}
            </option>
            {departments.map((d, idx) => {
              const deptName = typeof d === 'string' ? d : d.name;
              return (
                <option key={`${deptName}-${idx}`} value={deptName}>
                  {deptName}
                </option>
              );
            })}
          </select>
        </div>

        {/* 4) 이수 유형 (라디오 버튼) */}
        <div>
          <span style={labelStyle}>이수 유형</span>

          {!isTracksLoaded ? (
            <div style={placeholderBoxStyle}>
              {!selectedCollege
                ? '단과대학을 먼저 선택하세요'
                : hasDepartments && !selectedDepartment
                ? '학과(부)를 먼저 선택하세요'
                : '이수 유형 불러오는 중...'}
            </div>
          ) : tracks.length === 0 ? (
            <div style={placeholderBoxStyle}>해당 없음 (단일전공 기준)</div>
          ) : (
            <div
              role="radiogroup"
              aria-label="이수 유형"
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: '8px',
              }}
            >
              {tracks.map((t) => {
                const isSelected = selectedTrack === t.track;
                return (
                  <label
                    key={t.track}
                    style={{
                      flex: '1 1 0',
                      minWidth: '90px',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px',
                      padding: '9px 8px',
                      borderRadius: '8px',
                      border: isSelected
                        ? '1.5px solid #7c3aed'
                        : '1px solid #d1d5db',
                      backgroundColor: isSelected ? '#f5f3ff' : '#ffffff',
                      color: isSelected ? '#6d28d9' : '#374151',
                      fontSize: '13px',
                      fontWeight: isSelected ? 600 : 400,
                      cursor: 'pointer',
                      whiteSpace: 'nowrap',
                      transition: 'all 0.15s ease',
                    }}
                  >
                    <input
                      type="radio"
                      name="track"
                      value={t.track}
                      checked={isSelected}
                      onChange={(e) => setSelectedTrack(e.target.value)}
                      style={{
                        margin: 0,
                        accentColor: '#7c3aed',
                        cursor: 'pointer',
                      }}
                    />
                    <span>{t.label}</span>
                  </label>
                );
              })}
            </div>
          )}
        </div>

        <button
          type="submit"
          className="btn btn-primary"
          disabled={isSubmitDisabled}
          style={{ marginTop: '4px', padding: '11px' }}
        >
          {isLoading ? '요건 불러오는 중...' : '졸업 요건 조회하기'}
        </button>
      </form>
    </div>
  );
}