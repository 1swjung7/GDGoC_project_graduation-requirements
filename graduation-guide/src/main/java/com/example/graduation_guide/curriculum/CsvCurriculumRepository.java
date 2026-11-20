package com.example.graduation_guide.curriculum;

import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVParser;
import org.apache.commons.csv.CSVRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Repository;

import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeSet;

@Repository
public class CsvCurriculumRepository implements CurriculumRepository {

    private static final Logger log = LoggerFactory.getLogger(CsvCurriculumRepository.class);

    private static final String CURRICULUM_CSV = "data/curriculum.csv";

    private static final Set<String> FIXED_COLUMNS = Set.of(
            "doc_key", "college", "department", "total_credits", "note"
    );

    private final List<SourceDocument> sourceDocuments = new ArrayList<>();
    private final Map<String, SourceDocument> sourcesByDocKey = new LinkedHashMap<>();
    private final List<Curriculum> curriculums = new ArrayList<>();

    public CsvCurriculumRepository() {
        this(CURRICULUM_CSV);
    }

    /**
     * 테스트에서 다른 경로의 curriculum CSV(예: 의도적으로 잘못된 데이터)를 로드해 검증 실패를 확인할 수 있도록 열어 둔 생성자.
     */
    CsvCurriculumRepository(String curriculumPath) {
        loadSourceDocuments();
        validateYearCoverage();
        loadCurriculums(curriculumPath);
        log.info("커리큘럼 데이터 로드 완료: 문서 {}건, 학과별 요건 {}행", sourceDocuments.size(), curriculums.size());
    }

    @Override
    public Optional<Curriculum> find(int year, String college, String department) {
        String normalizedDepartment = department == null ? "" : department.trim();
        Optional<String> docKey = findDocKeyForYear(year);
        if (docKey.isEmpty()) {
            return Optional.empty();
        }
        return curriculums.stream()
                .filter(c -> c.docKey().equals(docKey.get())
                        && c.college().equals(college)
                        && c.department().equals(normalizedDepartment))
                .findFirst();
    }

    @Override
    public List<String> findColleges(int year) {
        Optional<String> docKey = findDocKeyForYear(year);
        if (docKey.isEmpty()) {
            return List.of();
        }
        Set<String> colleges = new LinkedHashSet<>();
        for (Curriculum c : curriculums) {
            if (c.docKey().equals(docKey.get())) {
                colleges.add(c.college());
            }
        }
        return List.copyOf(colleges);
    }

    @Override
    public List<String> findDepartments(int year, String college) {
        Optional<String> docKey = findDocKeyForYear(year);
        if (docKey.isEmpty()) {
            return List.of();
        }
        Set<String> departments = new LinkedHashSet<>();
        for (Curriculum c : curriculums) {
            if (c.docKey().equals(docKey.get()) && c.college().equals(college) && !c.department().isBlank()) {
                departments.add(c.department());
            }
        }
        return List.copyOf(departments);
    }

    @Override
    public Optional<SourceDocument> findSource(int year) {
        return findDocKeyForYear(year).map(sourcesByDocKey::get);
    }

    @Override
    public List<Integer> findSupportedYears() {
        Set<Integer> years = new TreeSet<>();
        for (SourceDocument doc : sourceDocuments) {
            for (int year = doc.yearFrom(); year <= doc.yearTo(); year++) {
                years.add(year);
            }
        }
        return List.copyOf(years);
    }

    @Override
    public List<SourceDocument> findSources(int year) {
        return sourceDocuments.stream()
                .filter(doc -> doc.covers(year))
                .toList();
    }

    private Optional<String> findDocKeyForYear(int year) {
        return sourceDocuments.stream()
                .filter(doc -> doc.covers(year))
                .map(SourceDocument::docKey)
                .findFirst();
    }

    // ---- 로딩 & 검증 ----

    private void loadSourceDocuments() {
        for (SourceDocument doc : SourceDocuments.ALL) {
            if (sourcesByDocKey.containsKey(doc.docKey())) {
                throw new CurriculumDataException(
                        "SourceDocuments: doc_key '%s'가 중복 정의되었습니다.".formatted(doc.docKey()));
            }
            if (doc.yearFrom() > doc.yearTo()) {
                throw new CurriculumDataException(
                        "SourceDocuments: doc_key '%s'의 yearFrom(%d)이 yearTo(%d)보다 큽니다."
                                .formatted(doc.docKey(), doc.yearFrom(), doc.yearTo()));
            }
            sourceDocuments.add(doc);
            sourcesByDocKey.put(doc.docKey(), doc);
        }

        if (sourceDocuments.isEmpty()) {
            throw new CurriculumDataException("SourceDocuments에 정의된 문서가 없습니다.");
        }
    }

    private void validateYearCoverage() {
        for (int year = SupportedYears.MIN; year <= SupportedYears.MAX; year++) {
            int currentYear = year;
            long matchCount = sourceDocuments.stream().filter(doc -> doc.covers(currentYear)).count();
            if (matchCount == 0) {
                throw new CurriculumDataException(
                        "source_documents.csv: 지원년도 %d를 포함하는 문서가 없습니다.".formatted(year));
            }
            if (matchCount > 1) {
                throw new CurriculumDataException(
                        "source_documents.csv: 지원년도 %d를 포함하는 문서가 %d개로 중복됩니다.".formatted(year, matchCount));
            }
        }
    }

    private void loadCurriculums(String curriculumPath) {
        try (Reader reader = openClasspathReader(curriculumPath);
             CSVParser parser = CSVFormat.DEFAULT.builder()
                     .setHeader()
                     .setSkipHeaderRecord(true)
                     .setTrim(true)
                     .get()
                     .parse(reader)) {

            List<RequirementCode> codeColumns = resolveCodeColumns(parser.getHeaderNames());
            Set<String> seenKeys = new HashSet<>();

            for (CSVRecord row : parser) {
                long lineNumber = row.getRecordNumber();

                String docKey = row.get("doc_key");
                String college = row.get("college");
                String department = row.isSet("department") ? row.get("department") : "";
                String note = row.isSet("note") ? row.get("note") : "";

                if (!sourcesByDocKey.containsKey(docKey)) {
                    throw new CurriculumDataException(
                            "curriculum.csv %d행: doc_key '%s'가 SourceDocuments에 정의되어 있지 않습니다.".formatted(lineNumber, docKey));
                }

                String dedupeKey = docKey + "|" + college + "|" + department;
                if (!seenKeys.add(dedupeKey)) {
                    throw new CurriculumDataException(
                            "curriculum.csv %d행: (doc_key=%s, college=%s, department=%s) 조합이 중복되었습니다."
                                    .formatted(lineNumber, docKey, college, department));
                }

                int totalCredits = parseRequiredInt(row, "total_credits", curriculumPath, lineNumber);
                if (totalCredits != 130 && totalCredits != 120) {
                    throw new CurriculumDataException(
                            "curriculum.csv %d행: total_credits는 130 또는 120이어야 하는데 %d입니다."
                                    .formatted(lineNumber, totalCredits));
                }

                Map<RequirementCode, Integer> credits = new LinkedHashMap<>();
                for (RequirementCode code : codeColumns) {
                    String raw = row.get(code.name());
                    if (raw != null && !raw.isBlank()) {
                        credits.put(code, parseCreditValue(raw, code.name(), lineNumber));
                    }
                }

                validateGroupSum(credits, RequirementCode.LIB_COMMON, RequirementCode.LIB_CORE,
                        RequirementCode.LIB_CAREER, RequirementCode.LIB_TOTAL, lineNumber);
                validateGroupSum(credits, RequirementCode.MAJOR_CORE, RequirementCode.MAJOR_ADV,
                        null, RequirementCode.MAJOR_TOTAL, lineNumber);
                validateGroupSum(credits, RequirementCode.DEEP_CORE, RequirementCode.DEEP_ADV,
                        null, RequirementCode.DEEP_TOTAL, lineNumber);
                validateGroupSum(credits, RequirementCode.DOUBLE_CORE, RequirementCode.DOUBLE_ADV,
                        null, RequirementCode.DOUBLE_TOTAL, lineNumber);

                curriculums.add(new Curriculum(docKey, college, department, totalCredits, credits, note));
            }
        } catch (IOException e) {
            throw new UncheckedIOException("curriculum.csv를 읽는 중 오류가 발생했습니다.", e);
        }

        if (curriculums.isEmpty()) {
            throw new CurriculumDataException("curriculum.csv에 데이터가 없습니다.");
        }
    }

    private List<RequirementCode> resolveCodeColumns(List<String> headerNames) {
        List<RequirementCode> codeColumns = new ArrayList<>();
        for (String name : headerNames) {
            if (FIXED_COLUMNS.contains(name)) {
                continue;
            }
            try {
                codeColumns.add(RequirementCode.valueOf(name));
            } catch (IllegalArgumentException e) {
                throw new CurriculumDataException(
                        "curriculum.csv 헤더: '%s'는 RequirementCode에 정의되지 않은 코드입니다.".formatted(name));
            }
        }
        return codeColumns;
    }

    /**
     * core 코드가 존재하는 행에 대해서만 core + adv(없으면 0) == total 을 검증한다.
     * careerOrNull은 교양 그룹에서만 사용되는 세 번째 가산 코드이다.
     */
    private void validateGroupSum(Map<RequirementCode, Integer> credits, RequirementCode core, RequirementCode adv,
                                   RequirementCode careerOrNull, RequirementCode total, long lineNumber) {
        if (!credits.containsKey(core)) {
            return;
        }
        if (!credits.containsKey(total)) {
            throw new CurriculumDataException(
                    "curriculum.csv %d행: %s가 있는데 %s가 없습니다.".formatted(lineNumber, core, total));
        }
        int sum = credits.get(core) + credits.getOrDefault(adv, 0);
        if (careerOrNull != null) {
            sum += credits.getOrDefault(careerOrNull, 0);
        }
        int expected = credits.get(total);
        if (sum != expected) {
            throw new CurriculumDataException(
                    "curriculum.csv %d행: %s 합계 검증 실패 (계산값=%d, %s=%d)"
                            .formatted(lineNumber, core, sum, total, expected));
        }
    }

    private int parseRequiredInt(CSVRecord row, String column, String file, long lineNumber) {
        String raw = row.isSet(column) ? row.get(column) : "";
        if (raw.isBlank()) {
            throw new CurriculumDataException("%s %d행: %s 값이 비어 있습니다.".formatted(file, lineNumber, column));
        }
        try {
            return Integer.parseInt(raw);
        } catch (NumberFormatException e) {
            throw new CurriculumDataException(
                    "%s %d행: %s 값 '%s'를 숫자로 해석할 수 없습니다.".formatted(file, lineNumber, column, raw));
        }
    }

    private int parseCreditValue(String raw, String columnName, long lineNumber) {
        try {
            return Integer.parseInt(raw);
        } catch (NumberFormatException e) {
            throw new CurriculumDataException(
                    "curriculum.csv %d행: %s 값 '%s'를 숫자로 해석할 수 없습니다.".formatted(lineNumber, columnName, raw));
        }
    }

    private Reader openClasspathReader(String path) throws IOException {
        return new InputStreamReader(new ClassPathResource(path).getInputStream(), StandardCharsets.UTF_8);
    }
}
