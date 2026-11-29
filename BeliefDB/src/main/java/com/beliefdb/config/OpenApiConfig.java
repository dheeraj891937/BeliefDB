package com.beliefdb.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.License;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class OpenApiConfig {
    @Bean
    OpenAPI beliefDbOpenApi() {
        return new OpenAPI()
                .info(new Info()
                        .title("BeliefDB API")
                        .version("1.0")
                        .description("A database abstraction for evolving, explainable conversational AI beliefs.")
                        .license(new License().name("MIT")));
    }
}
