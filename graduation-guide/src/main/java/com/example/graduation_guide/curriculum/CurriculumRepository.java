package com.example.graduation_guide.curriculum;

import java.util.List;
import java.util.Optional;

public interface CurriculumRepository {

    Optional<Curriculum> find(int year, String college, String department);

    List<String> findColleges(int year);

    List<String> findDepartments(int year, String college);

    Optional<SourceDocument> findSource(int year);

    /**
     * 지원하는 모든 입학년도를 오름차순 중복 없이 반환한다.
     */
    List<Integer> findSupportedYears();

    /**
     * 해당 입학년도에 적용되는 출처 문서 목록을 반환한다. 현재는 연도별로 항상 1건이지만,
     * 추후 한 연도에 여러 출처가 적용될 수 있도록 배열로 반환한다.
     */
    List<SourceDocument> findSources(int year);
}
