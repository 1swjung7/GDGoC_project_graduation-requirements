package com.example.graduation_guide.curriculum;

/**
 * 기본 졸업요건에 더해 학생이 선택적으로 이수할 수 있는 유형.
 */
public enum Track {
    DEEP("전공심화"),
    MINOR("부전공"),
    DOUBLE("복수전공"),
    TEACHING("교직이수");

    private final String label;

    Track(String label) {
        this.label = label;
    }

    public String label() {
        return label;
    }
}
