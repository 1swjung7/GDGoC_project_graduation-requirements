package com.example.graduation_guide.chat;

import com.example.graduation_guide.chat.dto.ChatRequest;
import com.example.graduation_guide.chat.dto.ChatResponse;
import com.example.graduation_guide.common.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "AI 챗봇 (스텁)", description = "자연어 질의를 외부 AI 서버로 위임하는 API. 이번 단계는 골격만 제공한다.")
@RestController
public class ChatController {

    private final ChatService chatService;

    public ChatController(ChatService chatService) {
        this.chatService = chatService;
    }

    @Operation(summary = "AI 챗봇 질의",
            description = "ai.server.url 설정값이 비어 있으면 AI_UNAVAILABLE 오류를 반환합니다. " +
                    "설정되어 있으면 해당 서버로 요청을 위임합니다. (AI 서버 응답 형식은 아직 합의 전이며 임시로 가정한 형식입니다)")
    @PostMapping("/api/chat")
    public ApiResponse<ChatResponse> ask(@RequestBody ChatRequest request) {
        return ApiResponse.ok(chatService.ask(request));
    }
}
