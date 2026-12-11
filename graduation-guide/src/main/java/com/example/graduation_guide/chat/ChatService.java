package com.example.graduation_guide.chat;

import com.example.graduation_guide.chat.dto.ChatRequest;
import com.example.graduation_guide.chat.dto.ChatResponse;
import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.client.ClientHttpRequestFactory;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import java.net.SocketTimeoutException;
import java.time.Duration;

@Service
public class ChatService {

    private final String aiServerUrl;
    private final RestClient restClient;

    public ChatService(
            @Value("${ai.server.url:}") String aiServerUrl,
            @Value("${ai.server.connect-timeout-ms:3000}") long connectTimeoutMs,
            @Value("${ai.server.read-timeout-ms:180000}") long readTimeoutMs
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

        return mapToChatResponse(callAiServer(request));
    }

    /**
     * AI 서버의 400/503/504/500 응답과 연결 실패·시간 초과를 우리 ErrorCode로 변환한다.
     * AI는 이미 {@code {error:{code,message}}} 형식으로 상태를 구분해 내려주므로 HTTP 상태코드 그대로 매핑한다.
     * AI의 500(INTERNAL_ERROR)과 그 밖의 예상치 못한 상태는 다시 던져 공통 500 처리로 흘려보낸다.
     */
    private AiServerResponseDto callAiServer(ChatRequest request) {
        try {
            return restClient.post()
                    .uri(aiServerUrl)
                    .body(request)
                    .retrieve()
                    .body(AiServerResponseDto.class);
        } catch (RestClientResponseException ex) {
            ErrorCode errorCode = mapAiHttpStatus(ex.getStatusCode());
            if (errorCode == null) {
                throw ex;
            }
            throw new ApiException(errorCode, "AI 서버가 오류를 반환했습니다: " + ex.getStatusCode());
        } catch (RestClientException ex) {
            // 연결 거부·DNS 실패는 ResourceAccessException으로, 응답 헤더까지 받은 뒤 본문을 읽다 타임아웃이 나면
            // readWithMessageConverters가 이를 일반 RestClientException으로 감싸 던진다. 두 경우 모두 원인 체인에서
            // SocketTimeoutException 유무로 타임아웃과 연결 불가를 구분한다.
            if (hasCause(ex, SocketTimeoutException.class)) {
                throw new ApiException(ErrorCode.AI_TIMEOUT, "AI 서버 응답이 제한 시간 내에 도착하지 않았습니다.");
            }
            throw new ApiException(ErrorCode.AI_UNAVAILABLE, "AI 서버에 연결할 수 없습니다.");
        }
    }

    private static boolean hasCause(Throwable ex, Class<? extends Throwable> type) {
        for (Throwable cur = ex; cur != null; cur = cur.getCause()) {
            if (type.isInstance(cur)) {
                return true;
            }
        }
        return false;
    }

    private ErrorCode mapAiHttpStatus(HttpStatusCode status) {
        if (status.value() == 400) {
            return ErrorCode.INVALID_INPUT;
        }
        if (status.value() == 503) {
            return ErrorCode.AI_UNAVAILABLE;
        }
        if (status.value() == 504) {
            return ErrorCode.AI_TIMEOUT;
        }
        return null;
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
