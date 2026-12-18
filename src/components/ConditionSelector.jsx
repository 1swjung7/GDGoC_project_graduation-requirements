import React, { useState, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';

export default function ConditionSelector({ onRequirementsLoaded, onError }) {
  const [years, setYears] = useState([]);
  const [colleges, setColleges] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [tracks, setTracks] = useState([]);

  const [selectedYear, setSelectedYear] = useState('');
  const [selectedCollege, setSelectedCollege] = useState('');
  const [hasDepartments, setHasDepartments] = useState(true);
  const [selectedDepartment, setSelectedDepartment] = useState('');
  const [selectedTrack, setSelectedTrack] = useState('');
  const [isTracksLoaded, setIsTracksLoaded] = useState(false);

  const [isLoading, setIsLoading] = useState(false);

  // 1. 초기 진입 시 입학년도 목록 불러오기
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

  // 2. 입학년도 변경 시 -> 단과대·학과·이수유형 초기화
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

  // 4. 학과 변경 시 -> 이수유형 조회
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
          trackLabel: matchedTrack?.label || '',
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

  return (
    <div className="card">
      <div className="form-card-header">
        <h2 className="form-card-title">학적 정보 입력</h2>
        <p className="form-card-subtitle">정확한 판정을 위해 정보를 입력해 주세요.</p>
      </div>

      <form onSubmit={handleSubmit} className="condition-form">
        {/* 1) 입학년도 */}
        <div className="condition-row">
          <label htmlFor="select-year" className="condition-label">
            입학년도
          </label>
          <select
            id="select-year"
            value={selectedYear}
            onChange={handleYearChange}
            className="condition-select"
          >
            <option value="">-- 입학년도 선택 --</option>
            {years.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </div>

        {/* 2) 단과대학 */}
        <div className="condition-row">
          <label htmlFor="select-college" className="condition-label">
            단과대학
          </label>
          <select
            id="select-college"
            value={selectedCollege}
            onChange={handleCollegeChange}
            disabled={!selectedYear}
            className="condition-select"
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

        {/* 3) 학과 */}
        <div className="condition-row">
          <label htmlFor="select-department" className="condition-label">
            학과
          </label>
          <select
            id="select-department"
            value={selectedDepartment}
            onChange={handleDepartmentChange}
            disabled={!selectedCollege || !hasDepartments}
            className="condition-select"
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

        {/* 4) 이수유형 */}
        <div className="condition-row condition-row-top">
          <span className="condition-label">이수유형</span>

          {!isTracksLoaded ? (
            <div className="condition-placeholder-box">
              {!selectedCollege
                ? '단과대학을 먼저 선택하세요'
                : hasDepartments && !selectedDepartment
                ? '학과(부)를 먼저 선택하세요'
                : '이수 유형 불러오는 중...'}
            </div>
          ) : tracks.length === 0 ? (
            <div className="condition-placeholder-box">해당 없음 (단일전공 기준)</div>
          ) : (
            <div
              role="radiogroup"
              aria-label="이수유형"
              className="track-radio-group"
            >
              {tracks.map((t) => {
                const isSelected = selectedTrack === t.track;
                return (
                  <label
                    key={t.track}
                    className={`track-radio-item ${isSelected ? 'selected' : ''}`}
                  >
                    <input
                      type="radio"
                      name="track"
                      value={t.track}
                      checked={isSelected}
                      onChange={(e) => setSelectedTrack(e.target.value)}
                      className="track-radio-input"
                    />
                    <span className="track-radio-circle" aria-hidden="true">
                      <span className="track-radio-dot" />
                    </span>
                    <span className="track-radio-text">{t.label}</span>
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
          style={{ marginTop: '12px', padding: '10px 16px' }}
        >
          {isLoading ? '요건 불러오는 중...' : '입력 완료'}
        </button>
      </form>
    </div>
  );
}