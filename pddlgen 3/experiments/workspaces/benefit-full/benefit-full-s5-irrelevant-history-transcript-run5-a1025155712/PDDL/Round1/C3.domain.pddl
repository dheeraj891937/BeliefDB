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

  (:action pickup-table-any-heavy-crane
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pickup-table-light-only-crane
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (not (heavy-capable ?c)) (not (heavy ?b)) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action unstack-any-heavy-crane
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b1) (on ?b1 ?b2))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action unstack-light-only-crane
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (not (heavy-capable ?c)) (not (heavy ?b1)) (clear ?b1) (on ?b1 ?b2))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (not (clear ?b1)) (clear ?b2))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)))
  )
)
