package com.example.graduation_guide.curriculum;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

public record Curriculum(
        String docKey,
        String college,
        String department,
        int totalCredits,
        Map<RequirementCode, Integer> credits,
        String note
) {
    public Curriculum(String docKey, String college, String department, int totalCredits,
                       Map<RequirementCode, Integer> credits, String note) {
        this.docKey = docKey;
        this.college = college;
        this.department = department == null ? "" : department;
        this.totalCredits = totalCredits;
        this.credits = Collections.unmodifiableMap(new LinkedHashMap<>(credits));
        this.note = note == null ? "" : note;
    }
}
