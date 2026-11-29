(define (domain blocksworld-crane-c1)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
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
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-table-flagged
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (flagged ?t) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (clear ?b1)) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (clear ?b1)) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t))
  )

  (:action put-down-table-flagged
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (flagged ?t) (not (sealed ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (clear ?b1) (on ?b1 ?b2) (not (clear ?b2)))
  )
)
