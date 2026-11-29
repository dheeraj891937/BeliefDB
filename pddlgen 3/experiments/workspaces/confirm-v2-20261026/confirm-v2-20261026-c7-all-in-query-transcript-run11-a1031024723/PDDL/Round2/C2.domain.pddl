(define (domain crane-blocks-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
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

  (:action pick-up-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (heavy ?b)) (not (flagged ?t)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (holding ?c ?b) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (holding ?c ?b) (clear ?under))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (holding ?c ?b)) (not (clear ?under)))
  )
)
