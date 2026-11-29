package com.beliefdb.api;

import com.beliefdb.config.BeliefDbSecurityProperties;
import com.beliefdb.security.JwtService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.Duration;

@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {
    private final BeliefDbSecurityProperties properties;
    private final JwtService jwtService;

    public AuthController(BeliefDbSecurityProperties properties, JwtService jwtService) {
        this.properties = properties;
        this.jwtService = jwtService;
    }

    @PostMapping("/dev-token")
    public TokenResponse devToken(@Valid @RequestBody TokenRequest request) {
        if (!properties.devTokenEnabled()) {
            throw new IllegalStateException("Development token endpoint is disabled.");
        }
        long ttlMinutes = request.ttlMinutes() == null ? 60 : request.ttlMinutes();
        return new TokenResponse(jwtService.createToken(request.subject(), Duration.ofMinutes(ttlMinutes)));
    }

    public record TokenRequest(
            @NotBlank String subject,
            @Min(1) @Max(1440) Long ttlMinutes
    ) {
    }

    public record TokenResponse(String token) {
    }
}
