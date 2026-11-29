package com.beliefdb;

import com.beliefdb.config.BeliefDbSecurityProperties;
import com.beliefdb.grounding.GroundingProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;

@SpringBootApplication
@EnableConfigurationProperties({BeliefDbSecurityProperties.class, GroundingProperties.class})
public class BeliefDbApplication {
    public static void main(String[] args) {
        SpringApplication.run(BeliefDbApplication.class, args);
    }
}
