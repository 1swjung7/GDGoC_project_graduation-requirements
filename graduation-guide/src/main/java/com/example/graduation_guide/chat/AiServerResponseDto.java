package com.example.graduation_guide.chat;

import com.example.graduation_guide.chat.dto.ChatSourceDto;

import java.util.List;

/**
 * AI 서버가 돌려줄 것으로 가정하는 원시 응답 형식. 아직 포맷이 확정되지 않았으므로
 * {@link ChatService}에서만 이 타입을 다루고, 우리 API 응답({@code ChatResponse})으로의 매핑도 그곳 한 곳에서만 한다.
 */
record AiServerResponseDto(String answer, List<ChatSourceDto> sources) {
}
