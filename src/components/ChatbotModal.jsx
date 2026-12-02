import React, { useState, useRef, useEffect } from 'react';
import { graduationApi } from '../api/graduationApi';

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

  const handleSendMessage = async (e) => {
    e.preventDefault();
    const query = inputQuestion.trim();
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

  const contextLabel = condition
    ? `${condition.year}학번 · ${condition.college}${condition.department ? ` ${condition.department}` : ''} 기준`
    : '학적 미선택 (전체 기준)';

  return (
    <>
      {/* 챗봇 플로팅 버튼 */}
      <button
        type="button"
        className="chatbot-fab"
        onClick={() => setIsOpen((prev) => !prev)}
        aria-label="AI 챗봇 열기"
      >
        💬
      </button>

      {/* 챗봇 대화 모달창 */}
      {isOpen && (
        <div className="chat-modal">
          <div className="chat-header">
            <div>
              <div>🎓 졸업요건 AI 챗봇</div>
              <div style={{ fontSize: '11px', opacity: 0.85, fontWeight: 400 }}>
                {contextLabel}
              </div>
            </div>
            <button
              type="button"
              className="chat-close-btn"
              onClick={() => setIsOpen(false)}
            >
              ✕
            </button>
          </div>

          <div className="chat-messages">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`chat-bubble ${msg.sender === 'user' ? 'chat-user' : 'chat-bot'}`}
              >
                <div style={{ whiteSpace: 'pre-line' }}>{msg.text}</div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="chat-source-box">
                    <strong>참고 출처:</strong>
                    {msg.sources.map((src, i) => (
                      <div key={i} style={{ marginTop: '4px' }}>
                        {src.url ? (
                          <a
                            href={src.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{ color: '#7c3aed', textDecoration: 'underline' }}
                          >
                            📄 {src.title} {src.page ? `(p.${src.page})` : ''} ↗
                          </a>
                        ) : (
                          <span>
                            📄 {src.title} {src.page ? `(p.${src.page})` : ''}
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {isLoading && (
              <div className="chat-bubble chat-bot">
                <span>답변을 작성하고 있습니다...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form className="chat-input-area" onSubmit={handleSendMessage}>
            <input
              type="text"
              placeholder="궁금한 점을 입력하세요..."
              value={inputQuestion}
              onChange={(e) => setInputQuestion(e.target.value)}
              disabled={isLoading}
            />
            <button
              type="submit"
              className="btn btn-primary"
              style={{ width: '70px', padding: '8px' }}
              disabled={isLoading || !inputQuestion.trim()}
            >
              전송
            </button>
          </form>
        </div>
      )}
    </>
  );
}