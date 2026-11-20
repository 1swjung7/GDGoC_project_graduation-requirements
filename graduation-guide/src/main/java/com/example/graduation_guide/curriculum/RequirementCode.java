package com.example.graduation_guide.curriculum;

public enum RequirementCode {
    LIB_COMMON("교양 공통", Group.LIB),
    LIB_CORE("교양 핵심", Group.LIB),
    LIB_CAREER("진로소양", Group.LIB),
    LIB_TOTAL("교양 계", Group.LIB),
    MAJOR_CORE("전공 핵심", Group.MAJOR),
    MAJOR_ADV("전공 심화", Group.MAJOR),
    MAJOR_TOTAL("전공 계", Group.MAJOR),
    DEEP_CORE("심화전공 핵심", Group.DEEP),
    DEEP_ADV("심화전공 심화", Group.DEEP),
    DEEP_TOTAL("심화전공 계", Group.DEEP),
    MINOR("부전공", Group.MINOR),
    DOUBLE_CORE("복수전공 핵심", Group.DOUBLE),
    DOUBLE_ADV("복수전공 심화", Group.DOUBLE),
    DOUBLE_TOTAL("복수전공 계", Group.DOUBLE),
    TEACHING("교직", Group.TEACHING);

    public enum Group {
        LIB, MAJOR, DEEP, MINOR, DOUBLE, TEACHING
    }

    private final String label;
    private final Group group;

    RequirementCode(String label, Group group) {
        this.label = label;
        this.group = group;
    }

    public String label() {
        return label;
    }

    public Group group() {
        return group;
    }
}
