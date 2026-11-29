package com.beliefdb.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "beliefdb.security")
public record BeliefDbSecurityProperties(
        boolean enabled,
        boolean devTokenEnabled,
        String issuer,
        String sharedSecret
) {
    public BeliefDbSecurityProperties {
        if (issuer == null || issuer.isBlank()) {
            issuer = "beliefdb";
        }
        if (sharedSecret == null || sharedSecret.isBlank()) {
            sharedSecret = "dev-only-change-me-change-me-change-me";
        }
    }
}
