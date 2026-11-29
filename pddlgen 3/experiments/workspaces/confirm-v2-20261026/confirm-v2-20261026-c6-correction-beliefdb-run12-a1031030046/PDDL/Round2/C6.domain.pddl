(define (domain crane-block-c6)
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

  (:action pick-up-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action put-down-on-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (heavy ?b)) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action put-down-on-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (heavy ?b) (heavy-capable ?c) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (clear ?b2) (holding ?c ?b1))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (clear ?b2) (holding ?c ?b1))
  )

  (:action stack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (not (heavy ?b1)) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)) (not (sealed ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (clear ?b2)) (not (holding ?c ?b1)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (heavy ?b1) (heavy-capable ?c) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)) (not (sealed ?b2)))
    :effect (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (clear ?b2)) (not (holding ?c ?b1)))
  )
)
