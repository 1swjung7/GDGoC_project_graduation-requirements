const BASE_URL = process.env.REACT_APP_API_BASE_URL || '';

const MOCK_DATA = {
  years: [2025, 2024, 2023, 2022, 2021],
  colleges: [
    { name: 'IT융합대학', hasDepartments: true },
    { name: '공과대학', hasDepartments: true },
    { name: '인문융합예술대학', hasDepartments: true },
    { name: '사회과학대학', hasDepartments: true },
    { name: '자연과학대학', hasDepartments: true },
  ],
  departments: {
    'IT융합대학': ['컴퓨터공학과', 'AI융합학부'],
    '공과대학': ['서비스디자인공학과', '융합보안공학과', '청정신소재공학과', '바이오식품공학과'],
    '인문융합예술대학': ['국어국문학과', '영어영문학과', '사학과', '문화예술경영학과'],
    '사회과학대학': ['정치외교학과', '심리학과', '경제학과', '미디어커뮤니케이션학과', '경영학부'],
    '자연과학대학': ['바이오생명과학과', '화학과'],
  },
  tracks: [
    {
      track: 'INTENSIVE',
      label: '전공심화',
      items: [{ code: 'track_major', label: '전공심화 추가 학점', required: 24 }],
    },
    {
      track: 'DUAL',
      label: '복수전공',
      items: [{ code: 'track_dual', label: '타과 복수전공 학점', required: 42 }],
    },
    {
      track: 'MINOR',
      label: '부전공',
      items: [{ code: 'track_minor', label: '타과 부전공 학점', required: 21 }],
    },
  ],
  requirements: {
    year: 2025,
    college: 'IT융합대학',
    department: '컴퓨터공학과',
    totalCredits: 130,
    inputFields: [
      { code: 'LIB_COMMON', label: '공통교양', required: 15 },
      { code: 'LIB_CORE', label: '핵심교양', required: 15 },
      { code: 'LIB_CAREER', label: '진로소양', required: 3 },
      { code: 'MAJOR_CORE', label: '전공 핵심', required: 24 },
      { code: 'MAJOR_ADV', label: '전공 심화', required: 18 },
    ],
    referenceItems: [
      { label: '전공 계', credits: 42 },
      { label: '졸업논문/시험', credits: 0 },
    ],
    source: {
      title: '2026학년도 성신여자대학교 졸업가이드',
      page: 21,
      url: 'https://www.sungshin.ac.kr',
    },
  },
};

export const graduationApi = {
  async checkHealth() {
    throw new Error('백엔드 미실행 (로컬 목업 모드)');
  },

  async getYears() {
    return MOCK_DATA.years;
  },

  async getColleges(year) {
    return MOCK_DATA.colleges;
  },

  async getDepartments(year, college) {
    return MOCK_DATA.departments[college] || ['컴퓨터공학과'];
  },

  async getTracks(year, college, department) {
    return MOCK_DATA.tracks;
  },

  async getRequirements(year, college, department) {
    return {
      ...MOCK_DATA.requirements,
      year: Number(year),
      college,
      department: department || '컴퓨터공학과',
    };
  },

  async checkGraduation(payload) {
    const completed = payload.completed || {};
    const fields = MOCK_DATA.requirements.inputFields;
    let totalShortage = 0;

    const results = fields.map((f) => {
      const userVal = Number(completed[f.code] || 0);
      const shortage = Math.max(0, f.required - userVal);
      totalShortage += shortage;
      return {
        code: f.code,
        label: f.label,
        required: f.required,
        completed: userVal,
        shortage,
        met: shortage === 0,
      };
    });

    const totalRequired = MOCK_DATA.requirements.totalCredits;
    const userTotal = Number(payload.totalCredits || 0);
    const totalCreditShortage = Math.max(0, totalRequired - userTotal);
    const overallMet = totalShortage === 0 && totalCreditShortage === 0;

    return {
      overallMet,
      results,
      total: {
        required: totalRequired,
        completed: userTotal,
        shortage: totalCreditShortage,
        met: totalCreditShortage === 0,
      },
      track: payload.track === 'NONE' ? '단일전공' : payload.track,
      notice: '2026 성신여자대학교 졸업가이드 컴퓨터공학과 기준 시뮬레이션 결과입니다.',
    };
  },

  async sendChatMessage(payload) {
    return {
      answer: `[성신여대 AI 안내] ${payload.year || 2025}학년도 ${payload.college || 'IT융합대학'} ${payload.department || '컴퓨터공학과'} 기준 졸업 총 요구학점은 130학점입니다. 컴퓨터공학과는 졸업논문/실기/시험 미시행 학과입니다.`,
      sources: [
        {
          title: '2026학년도 성신여자대학교 졸업가이드',
          page: 21,
          url: 'https://www.sungshin.ac.kr',
        },
      ],
    };
  },
};