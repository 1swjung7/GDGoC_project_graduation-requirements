package com.example.graduation_guide.chat;

import com.example.graduation_guide.chat.dto.ChatRequest;
import com.example.graduation_guide.chat.dto.ChatResponse;
import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.time.Duration;

@Service
public class ChatService {

    private final String aiServerUrl;
    private final RestClient restClient;

    public ChatService(
            @Value("${ai.server.url:}") String aiServerUrl,
            @Value("${ai.server.connect-timeout-ms:3000}") long connectTimeoutMs,
            @Value("${ai.server.read-timeout-ms:15000}") long readTimeoutMs
    ) {
        this.aiServerUrl = aiServerUrl;

        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofMillis(connectTimeoutMs));
        factory.setReadTimeout(Duration.ofMillis(readTimeoutMs));
        ClientHttpRequestFactory requestFactory = factory;
        this.restClient = RestClient.builder().requestFactory(requestFactory).build();
    }

    public ChatResponse ask(ChatRequest request) {
        if (aiServerUrl == null || aiServerUrl.isBlank()) {
            throw new ApiException(ErrorCode.AI_UNAVAILABLE, "AI 서버가 설정되어 있지 않습니다.");
        }

        AiServerResponseDto aiResponse = restClient.post()
                .uri(aiServerUrl)
                .body(request)
                .retrieve()
                .body(AiServerResponseDto.class);

        return mapToChatResponse(aiResponse);
    }

    /**
     * AI 서버 응답 -> 우리 API 응답 형식으로의 매핑은 이 메서드 한 곳에서만 수행한다.
     * AI 서버 응답 형식이 확정되면 이 메서드만 수정하면 된다.
     */
    private ChatResponse mapToChatResponse(AiServerResponseDto aiResponse) {
        if (aiResponse == null) {
            throw new ApiException(ErrorCode.AI_UNAVAILABLE, "AI 서버 응답이 비어 있습니다.");
        }
        return new ChatResponse(aiResponse.answer(), aiResponse.sources());
    }
}
