package com.example.graduation_guide.chat;

import com.example.graduation_guide.chat.dto.ChatRequest;
import com.example.graduation_guide.chat.dto.ChatResponse;
import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.client.RestClientResponseException;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ChatServiceTest {

    private HttpServer server;

    @AfterEach
    void tearDown() {
        if (server != null) {
            server.stop(0);
        }
    }

    private HttpServer startStubAiServer(int statusCode, String body, long bodyDelayMs) throws IOException {
        HttpServer stub = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        stub.createContext("/chat", exchange -> {
            byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
            exchange.getResponseHeaders().add("Content-Type", "application/json");
            // 헤더는 즉시 보내고(청크 전송) 본문만 지연시켜야 클라이언트가 Content-Type을 정상적으로 받은 뒤
            // 본문을 기다리다 읽기 타임아웃에 걸리는 상황을 재현할 수 있다.
            exchange.sendResponseHeaders(statusCode, bodyDelayMs > 0 ? 0 : bytes.length);
            if (bodyDelayMs > 0) {
                try {
                    Thread.sleep(bodyDelayMs);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            }
            exchange.getResponseBody().write(bytes);
            exchange.close();
        });
        stub.start();
        return stub;
    }

    private String urlOf(HttpServer stub) {
        return "http://127.0.0.1:" + stub.getAddress().getPort() + "/chat";
    }

    private ChatRequest sampleRequest() {
        return new ChatRequest("졸업하려면 총 몇 학점이 필요해?", 2023, "지식서비스공과대학", "컴퓨터공학과");
    }

    @Test
    void ask_blankUrl_throwsAiUnavailable() {
        ChatService service = new ChatService("", 3000, 3000);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.AI_UNAVAILABLE);
    }

    @Test
    void ask_success_mapsAiResponseToChatResponse() throws IOException {
        server = startStubAiServer(200,
                "{\"answer\":\"테스트 답변\",\"sources\":[{\"title\":\"졸업가이드\",\"page\":16,\"url\":null}]}", 0);
        ChatService service = new ChatService(urlOf(server), 3000, 3000);

        ChatResponse response = service.ask(sampleRequest());

        assertThat(response.answer()).isEqualTo("테스트 답변");
        assertThat(response.sources()).hasSize(1);
        assertThat(response.sources().get(0).title()).isEqualTo("졸업가이드");
        assertThat(response.sources().get(0).page()).isEqualTo(16);
    }

    @Test
    void ask_aiReturns400_throwsInvalidInput() throws IOException {
        server = startStubAiServer(400, "{\"error\":{\"code\":\"INVALID_INPUT\",\"message\":\"bad\"}}", 0);
        ChatService service = new ChatService(urlOf(server), 3000, 3000);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.INVALID_INPUT);
    }

    @Test
    void ask_aiReturns503_throwsAiUnavailable() throws IOException {
        server = startStubAiServer(503, "{\"error\":{\"code\":\"AI_UNAVAILABLE\",\"message\":\"down\"}}", 0);
        ChatService service = new ChatService(urlOf(server), 3000, 3000);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.AI_UNAVAILABLE);
    }

    @Test
    void ask_aiReturns504_throwsAiTimeout() throws IOException {
        server = startStubAiServer(504, "{\"error\":{\"code\":\"AI_TIMEOUT\",\"message\":\"slow\"}}", 0);
        ChatService service = new ChatService(urlOf(server), 3000, 3000);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.AI_TIMEOUT);
    }

    @Test
    void ask_aiReturns500_propagatesAsUnexpectedException() throws IOException {
        // AI의 500(INTERNAL_ERROR)은 ApiException으로 감싸지 않고 그대로 던져
        // GlobalExceptionHandler의 공통 500 처리로 흘려보낸다.
        server = startStubAiServer(500, "{\"error\":{\"code\":\"INTERNAL_ERROR\",\"message\":\"oops\"}}", 0);
        ChatService service = new ChatService(urlOf(server), 3000, 3000);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(RestClientResponseException.class);
    }

    @Test
    void ask_connectionRefused_throwsAiUnavailable() {
        // 아무도 듣고 있지 않은 포트로 요청해 연결 거부 상황을 재현한다.
        ChatService service = new ChatService("http://127.0.0.1:1/chat", 1000, 3000);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.AI_UNAVAILABLE);
    }

    @Test
    void ask_readTimeout_throwsAiTimeout() throws IOException {
        server = startStubAiServer(200, "{\"answer\":\"too late\",\"sources\":[]}", 500);
        ChatService service = new ChatService(urlOf(server), 3000, 100);

        assertThatThrownBy(() -> service.ask(sampleRequest()))
                .isInstanceOf(ApiException.class)
                .extracting(ex -> ((ApiException) ex).errorCode())
                .isEqualTo(ErrorCode.AI_TIMEOUT);
    }
}
