package com.example.graduation_guide.curriculum;

import com.example.graduation_guide.common.ApiException;
import com.example.graduation_guide.common.ErrorCode;

public final class SupportedYears {

    public static final int MIN = 2021;
    public static final int MAX = 2025;

    private SupportedYears() {
    }

    public static void validate(int year) {
        if (year < MIN || year > MAX) {
            throw new ApiException(ErrorCode.INVALID_YEAR,
                    "지원하지 않는 입학년도입니다. year=%d (지원 범위: %d~%d)".formatted(year, MIN, MAX));
        }
    }
}
