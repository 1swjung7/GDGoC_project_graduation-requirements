const BASE_URL = process.env.REACT_APP_API_BASE_URL || '';

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  let body = null;
  try {
    body = await response.json();
  } catch (e) {
    throw new Error(`서버 응답을 해석할 수 없습니다. (HTTP ${response.status})`);
  }

  if (!response.ok || !body || body.success === false) {
    const message =
      body?.error?.message || `요청 처리 중 오류가 발생했습니다. (HTTP ${response.status})`;
    throw new Error(message);
  }

  return body.data;
}

export const graduationApi = {
  // 10. 서버 상태 확인
  async checkHealth() {
    return request('/api/health');
  },

  // 1. 입학년도 목록 조회
  async getYears() {
    return request('/api/years');
  },

  // 2. 단과대 목록 조회
  async getColleges(year) {
    return request(`/api/colleges?year=${encodeURIComponent(year)}`);
  },

  // 3. 학과 목록 조회 (학과가 없는 단과대는 빈 배열 [] 반환)
  async getDepartments(year, college) {
    return request(
      `/api/departments?year=${encodeURIComponent(year)}&college=${encodeURIComponent(college)}`
    );
  },

  // 4. 이수 유형 목록 조회
  async getTracks(year, college, department) {
    const dept = department ?? '';
    return request(
      `/api/tracks?year=${encodeURIComponent(year)}&college=${encodeURIComponent(college)}&department=${encodeURIComponent(dept)}`
    );
  },

  // 5. 졸업요건 조회
  async getRequirements(year, college, department) {
    const dept = department ?? '';
    return request(
      `/api/requirements?year=${encodeURIComponent(year)}&college=${encodeURIComponent(college)}&department=${encodeURIComponent(dept)}`
    );
  },

  // 6. 졸업요건 충족 판정
  async checkGraduation(payload) {
    return request('/api/graduation/check', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  // 7. 공식 출처 문서 목록 조회
  async getSources(year) {
    const query = year ? `?year=${encodeURIComponent(year)}` : '';
    return request(`/api/sources${query}`);
  },

  // 8. 항목 코드표 조회
  async getCodes() {
    return request('/api/codes');
  },

  // 9. AI 챗봇 질문 전송
  async sendChatMessage(payload) {
    return request('/api/chat', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
};