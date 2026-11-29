(define (domain block-crane-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?b - block)
    (flagged ?x - object)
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

  (:action pick-up-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (heavy ?b)) (not (flagged ?t)) (not (flagged ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (not (flagged ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (heavy ?b1)) (not (flagged ?b1)) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b1) (on ?b1 ?b2) (clear ?b1) (not (flagged ?b1)) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)) (not (flagged ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)) (not (flagged ?b1)) (not (flagged ?b2)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (on ?b1 ?b2) (not (clear ?b2)) (clear ?b1))
  )
)
