(define (domain block-crane-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table-heavy-only
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pickup-table-standard-only
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (not (heavy-capable ?c)) (not (heavy ?b)) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action unstack-heavy-only
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b1) (clear ?b1) (on ?b1 ?b2))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action unstack-standard-only
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (not (heavy-capable ?c)) (not (heavy ?b1)) (clear ?b1) (on ?b1 ?b2))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (clear ?b2)) (not (holding ?c ?b1)))
  )
)
