package com.beliefdb.query;

import com.beliefdb.domain.Belief;
import org.springframework.data.jpa.domain.Specification;

public final class BeliefSpecifications {
    private BeliefSpecifications() {
    }

    public static Specification<Belief> matching(BeliefSearchCriteria criteria) {
        Specification<Belief> specification = Specification.where(null);
        if (criteria.entityId() != null && !criteria.entityId().isBlank()) {
            specification = specification.and((root, query, cb) -> cb.equal(root.get("entityId"), criteria.entityId()));
        }
        if (criteria.relation() != null && !criteria.relation().isBlank()) {
            specification = specification.and((root, query, cb) -> cb.equal(root.get("relation"), criteria.relation()));
        }
        if (criteria.status() != null) {
            specification = specification.and((root, query, cb) -> cb.equal(root.get("status"), criteria.status()));
        }
        if (criteria.beliefType() != null) {
            specification = specification.and((root, query, cb) -> cb.equal(root.get("beliefType"), criteria.beliefType()));
        }
        if (criteria.minConfidence() != null) {
            specification = specification.and((root, query, cb) -> cb.greaterThanOrEqualTo(root.get("confidence"), criteria.minConfidence()));
        }
        if (criteria.createdAfter() != null) {
            specification = specification.and((root, query, cb) -> cb.greaterThanOrEqualTo(root.get("createdAt"), criteria.createdAfter()));
        }
        if (criteria.createdBefore() != null) {
            specification = specification.and((root, query, cb) -> cb.lessThanOrEqualTo(root.get("createdAt"), criteria.createdBefore()));
        }
        return specification;
    }
}
