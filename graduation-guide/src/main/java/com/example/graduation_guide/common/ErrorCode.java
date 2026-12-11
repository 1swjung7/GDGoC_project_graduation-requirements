package com.example.graduation_guide.common;

import org.springframework.http.HttpStatus;

public enum ErrorCode {
    INVALID_YEAR(HttpStatus.BAD_REQUEST),
    NOT_FOUND(HttpStatus.NOT_FOUND),
    INVALID_INPUT(HttpStatus.BAD_REQUEST),
    AI_UNAVAILABLE(HttpStatus.SERVICE_UNAVAILABLE),
    AI_TIMEOUT(HttpStatus.GATEWAY_TIMEOUT);

    private final HttpStatus httpStatus;

    ErrorCode(HttpStatus httpStatus) {
        this.httpStatus = httpStatus;
    }

    public HttpStatus httpStatus() {
        return httpStatus;
    }
}
