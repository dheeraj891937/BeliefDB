(define (domain blocksworld-crane-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?x)
    (flagged ?x)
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

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action put-down-marked-on-flagged-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (flagged ?t) (marked ?b))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action put-down-sealed-on-flagged-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (flagged ?t) (sealed ?b))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)) (not (holding ?c ?b1)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (clear ?b2) (not (on ?b1 ?b2)) (not (clear ?b1)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (clear ?b2) (not (on ?b1 ?b2)) (not (clear ?b1)))
  )
)
