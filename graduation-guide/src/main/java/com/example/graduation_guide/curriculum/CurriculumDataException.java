package com.example.graduation_guide.curriculum;

/**
 * 시작 시 커리큘럼 CSV 데이터 검증에 실패했을 때 던진다. 이 예외가 발생하면 애플리케이션 컨텍스트는 기동되지 않는다.
 */
public class CurriculumDataException extends RuntimeException {

    public CurriculumDataException(String message) {
        super(message);
    }
}
