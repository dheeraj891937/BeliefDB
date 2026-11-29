package com.beliefdb.repository;

import com.beliefdb.domain.Belief;
import com.beliefdb.domain.BeliefStatus;
import com.beliefdb.domain.BeliefType;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@DataJpaTest
@Testcontainers
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@EnabledIfEnvironmentVariable(named = "RUN_TESTCONTAINERS", matches = "true")
class BeliefRepositoryIntegrationTest {
    @Container
    static final PostgreSQLContainer<?> POSTGRES = new PostgreSQLContainer<>("postgres:16")
            .withDatabaseName("beliefdb")
            .withUsername("beliefdb")
            .withPassword("beliefdb");

    @DynamicPropertySource
    static void postgresProperties(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", POSTGRES::getJdbcUrl);
        registry.add("spring.datasource.username", POSTGRES::getUsername);
        registry.add("spring.datasource.password", POSTGRES::getPassword);
    }

    @Autowired
    private BeliefRepository repository;

    @Test
    void findsActiveBeliefsByEntityAndRelatedRelation() {
        repository.save(Belief.builder()
                .entityId("user")
                .entityType("USER")
                .relation("preferred_topic")
                .value("Java")
                .confidence(0.91)
                .status(BeliefStatus.ACTIVE)
                .beliefType(BeliefType.OPINION)
                .sourceStatement("I like Java.")
                .build());

        List<Belief> results = repository.findByEntityIdAndRelationInAndStatus(
                "user",
                List.of("preferred_topic"),
                BeliefStatus.ACTIVE
        );

        assertThat(results).hasSize(1);
        assertThat(results.getFirst().getValue()).isEqualTo("Java");
    }
}
