import React, { useState, useRef, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';
import chatbotIconImg from '../assets/chatbot-icon.png';
import grandlyLogoImg from '../assets/Grandly.png';
import externalLinkImg from '../assets/external-link.png';

const RECOMMENDED_QUESTIONS = [
  '졸업하려면 총 몇 학점이 필요해?',
  '심폐소생술 실습은 몇 회 해야 해?',
  '조기졸업 평점 기준 알려줘',
];

export default function ChatbotModal({ condition }) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    {
      sender: 'bot',
      text: '안녕하세요! 졸업 요건에 대해 궁금한 점을 질문해 주세요.',
      sources: [],
    },
  ]);
  const [inputQuestion, setInputQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen]);

  const sendQuery = async (rawQuery) => {
    const query = rawQuery.trim();
    if (!query || isLoading) return;

    const userMessage = { sender: 'user', text: query, sources: [] };
    setMessages((prev) => [...prev, userMessage]);
    setInputQuestion('');
    setIsLoading(true);

    const payload = {
      question: query,
      year: condition?.year ? Number(condition.year) : null,
      college: condition?.college || null,
      department: condition?.department || null,
    };

    try {
      const response = await graduationApi.sendChatMessage(payload);
      const botMessage = {
        sender: 'bot',
        text: response.answer,
        sources: response.sources || [],
      };
      setMessages((prev) => [...prev, botMessage]);
    } catch (err) {
      const errorMessage = {
        sender: 'bot',
        text: `안내: ${err.message || '답변을 불러오지 못했습니다.'}`,
        sources: [],
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = (e) => {
    e.preventDefault();
    sendQuery(inputQuestion);
  };

  const contextLabel = condition
    ? '✓ 학적 정보 연동됨'
    : '학적 정보 미선택';

  return (
    <>
      {/* 챗봇 플로팅 버튼 */}
      <button
        type="button"
        className="chatbot-fab"
        onClick={() => setIsOpen((prev) => !prev)}
        aria-label="Grandly에게 물어보기"
      >
        <img src={chatbotIconImg} alt="" className="chatbot-fab-icon" />
        <span className="chatbot-fab-text">Grandly에게 물어보기</span>
      </button>

      {/* 챗봇 대화 모달창 */}
      {isOpen && (
        <div className="chat-modal-v2">
          <div className="chat-header-v2">
            <div>
              <div className="chat-header-title">Grandly</div>
              <div className="chat-header-subtitle">
                복잡한 졸업 요건, 그랜들리에게 물어보세요.
              </div>
            </div>

            <div className="chat-header-right">
              <span className="chat-context-pill">{contextLabel}</span>
              <button
                type="button"
                className="chat-close-btn-v2"
                onClick={() => setIsOpen(false)}
                aria-label="닫기"
              >
                ✕
              </button>
            </div>
          </div>

          <div className="chat-messages-v2">
            {messages.map((msg, index) =>
              msg.sender === 'user' ? (
                <div key={index} className="chat-row-user">
                  <div className="chat-bubble-user-v2">{msg.text}</div>
                </div>
              ) : (
                <div key={index} className="chat-row-bot">
                  <div className="chat-bot-avatar">
                    <img src={grandlyLogoImg} alt="" />
                  </div>
                  <div className="chat-bot-content">
                    <div className="chat-bot-text">{msg.text}</div>

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="chat-source-chip-list">
                        {msg.sources.map((src, i) =>
                          src.url ? (
                            <a
                              key={i}
                              href={src.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="chat-source-chip"
                            >
                              <span>
                                참고 규정: {src.title}
                                {src.page ? ` (p.${src.page})` : ''}
                              </span>
                              <img src={externalLinkImg} alt="" />
                            </a>
                          ) : (
                            <span key={i} className="chat-source-chip">
                              참고 규정: {src.title}
                              {src.page ? ` (p.${src.page})` : ''}
                            </span>
                          )
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )
            )}

            {/* 초기 상태 추천 질문 칩 */}
            {messages.length === 1 && !isLoading && (
              <div className="chat-recommend-list">
                {RECOMMENDED_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    className="chat-recommend-chip"
                    onClick={() => sendQuery(q)}
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}

            {isLoading && (
              <div className="chat-row-bot">
                <div className="chat-bot-avatar">
                  <img src={grandlyLogoImg} alt="" />
                </div>
                <div className="chat-bot-content">
                  <div className="chat-bot-text" style={{ color: '#8c9499' }}>
                    답변을 작성하고 있습니다... (최대 1~2분 소요될 수 있습니다)
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form className="chat-input-wrapper" onSubmit={handleSendMessage}>
            <div className="chat-input-box">
              <input
                type="text"
                maxLength={4000}
                placeholder="궁금한 점을 자유롭게 물어보세요."
                value={inputQuestion}
                onChange={(e) => setInputQuestion(e.target.value)}
                disabled={isLoading}
              />
              <button
                type="submit"
                className="chat-send-circle-btn"
                disabled={isLoading || !inputQuestion.trim()}
                aria-label="전송"
              >
                ↑
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}