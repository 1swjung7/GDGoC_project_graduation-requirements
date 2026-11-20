package com.example.graduation_guide.common;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {

    @Bean
    public OpenAPI graduationGuideOpenApi() {
        return new OpenAPI().info(new Info()
                .title("성신여대 졸업요건 안내 API")
                .description("입학년도·단과대·학과별 졸업요건과 이수 유형(전공심화/부전공/복수전공)을 조회하고, " +
                        "이수 학점으로 항목별 충족 여부를 규칙 기반으로 판정하는 API입니다.")
                .version("v1"));
    }
}
