package com.example.graduation_guide.curriculum;

import java.util.List;

/**
 * leaves: 판정 대상(입력칸)이 되는 코드. referenceItems: 조회 전용(참고용) 코드.
 */
public record ResolvedRequirements(List<RequirementCode> leaves, List<RequirementCode> referenceItems) {
}
