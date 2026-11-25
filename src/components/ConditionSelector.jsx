import React, { useState, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';

export default function ConditionSelector({ onRequirementsLoaded, onError }) {
  const [years, setYears] = useState([]);
  const [colleges, setColleges] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [tracks, setTracks] = useState([]);

  const [selectedYear, setSelectedYear] = useState('');
  const [selectedCollege, setSelectedCollege] = useState('');
  const [selectedDepartment, setSelectedDepartment] = useState('');
  const [selectedTrack, setSelectedTrack] = useState('NONE');

  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    async function loadYears() {
      try {
        const yearList = await graduationApi.getYears();
        setYears(yearList || []);
        if (yearList && yearList.length > 0) {
          setSelectedYear(yearList[0]);
        }
      } catch (err) {
        onError?.(err.message || '입학년도 목록 조회 실패');
      }
    }
    loadYears();
  }, [onError]);

  useEffect(() => {
    if (!selectedYear) return;
    async function loadColleges() {
      try {
        const collegeList = await graduationApi.getColleges(selectedYear);
        setColleges(collegeList || []);
        if (collegeList && collegeList.length > 0) {
          setSelectedCollege(collegeList[0].name);
        } else {
          setSelectedCollege('');
          setDepartments([]);
        }
      } catch (err) {
        onError?.(err.message || '단과대 목록 조회 실패');
      }
    }
    loadColleges();
  }, [selectedYear, onError]);

  useEffect(() => {
    if (!selectedYear || !selectedCollege) return;
    async function loadDepartments() {
      try {
        const deptList = await graduationApi.getDepartments(selectedYear, selectedCollege);
        setDepartments(deptList || []);
        setSelectedDepartment(deptList && deptList.length > 0 ? deptList[0] : '');
      } catch (err) {
        onError?.(err.message || '학과 목록 조회 실패');
      }
    }
    loadDepartments();
  }, [selectedYear, selectedCollege, onError]);

  useEffect(() => {
    if (!selectedYear || !selectedCollege) return;
    async function loadTracks() {
      try {
        const trackList = await graduationApi.getTracks(selectedYear, selectedCollege, selectedDepartment);
        setTracks(trackList || []);
        setSelectedTrack('NONE');
      } catch (err) {
        setTracks([]);
        setSelectedTrack('NONE');
      }
    }
    loadTracks();
  }, [selectedYear, selectedCollege, selectedDepartment]);

  const handleLoadRequirements = async () => {
    if (!selectedYear || !selectedCollege) {
      alert('입학년도와 단과대학을 선택해 주세요.');
      return;
    }

    setIsLoading(true);
    onError?.('');

    try {
      const data = await graduationApi.getRequirements(selectedYear, selectedCollege, selectedDepartment);
      const currentTrackObj = tracks.find((t) => t.track === selectedTrack);
      const trackItems = currentTrackObj ? currentTrackObj.items : [];

      onRequirementsLoaded?.({
        requirements: data,
        trackItems,
        condition: {
          year: Number(selectedYear),
          college: selectedCollege,
          department: selectedDepartment,
          track: selectedTrack,
        },
      });
    } catch (err) {
      onError?.(err.message || '졸업 요건 조회 실패');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="card">
      <h2 className="card-title">
        <span>📋</span> 1. 학적 조건 선택
      </h2>

      <div className="form-group">
        <label className="form-label" htmlFor="yearSelect">입학년도</label>
        <select
          id="yearSelect"
          className="select-control"
          value={selectedYear}
          onChange={(e) => setSelectedYear(e.target.value)}
        >
          {years.map((y) => (
            <option key={y} value={y}>
              {y}학년도 입학
            </option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label className="form-label" htmlFor="collegeSelect">단과대학</label>
        <select
          id="collegeSelect"
          className="select-control"
          value={selectedCollege}
          onChange={(e) => setSelectedCollege(e.target.value)}
          disabled={colleges.length === 0}
        >
          {colleges.map((c) => (
            <option key={c.name} value={c.name}>
              {c.name} {c.hasDepartments ? '(학과 구분 있음)' : ''}
            </option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label className="form-label" htmlFor="deptSelect">학과</label>
        <select
          id="deptSelect"
          className="select-control"
          value={selectedDepartment}
          onChange={(e) => setSelectedDepartment(e.target.value)}
        >
          {departments.length === 0 ? (
            <option value="">해당 없음 (단과대 공통)</option>
          ) : (
            departments.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))
          )}
        </select>
      </div>

      <div className="form-group">
        <label className="form-label">이수 유형 선택</label>
        <div className="radio-group">
          <label className={`radio-label ${selectedTrack === 'NONE' ? 'active' : ''}`}>
            <input
              type="radio"
              name="trackOption"
              value="NONE"
              checked={selectedTrack === 'NONE'}
              onChange={() => setSelectedTrack('NONE')}
            />
            선택 안함
          </label>
          {tracks.map((t) => (
            <label
              key={t.track}
              className={`radio-label ${selectedTrack === t.track ? 'active' : ''}`}
            >
              <input
                type="radio"
                name="trackOption"
                value={t.track}
                checked={selectedTrack === t.track}
                onChange={() => setSelectedTrack(t.track)}
              />
              {t.label}
            </label>
          ))}
        </div>
      </div>

      <button
        type="button"
        className="btn btn-primary"
        onClick={handleLoadRequirements}
        disabled={isLoading || !selectedYear || !selectedCollege}
        style={{ marginTop: '10px' }}
      >
        {isLoading ? '요건 불러오는 중...' : '요건 조회하기'}
      </button>
    </div>
  );
}