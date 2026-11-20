package com.example.graduation_guide.curriculum;

public record SourceDocument(
        String docKey,
        String title,
        int yearFrom,
        int yearTo,
        Integer page,
        String url
) {
    public boolean covers(int year) {
        return yearFrom <= year && year <= yearTo;
    }
}
