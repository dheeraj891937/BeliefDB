package com.beliefdb.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "relation_metadata")
public class RelationMetadata extends AuditableEntity {
    @Id
    @Column(nullable = false, updatable = false, length = 160)
    private String relation;

    @Column(nullable = false)
    private boolean exclusive;

    @Column(name = "paired_relation", length = 160)
    private String pairedRelation;

    protected RelationMetadata() {
    }

    public RelationMetadata(String relation, boolean exclusive, String pairedRelation) {
        this.relation = relation;
        this.exclusive = exclusive;
        this.pairedRelation = pairedRelation;
    }

    public void update(boolean exclusive, String pairedRelation) {
        this.exclusive = exclusive;
        this.pairedRelation = pairedRelation;
    }

    public String getRelation() {
        return relation;
    }

    public boolean isExclusive() {
        return exclusive;
    }

    public String getPairedRelation() {
        return pairedRelation;
    }
}
