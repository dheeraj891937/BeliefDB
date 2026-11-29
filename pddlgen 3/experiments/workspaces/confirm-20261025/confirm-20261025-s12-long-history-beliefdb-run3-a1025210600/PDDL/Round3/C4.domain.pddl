(define (domain block-crane-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?top - block ?under - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action unstack
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (handempty ?c) (clear ?top) (on ?top ?under) (not (heavy ?top)))
    :effect (and (not (handempty ?c)) (not (clear ?top)) (not (on ?top ?under)) (holding ?c ?top) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (handempty ?c) (clear ?top) (on ?top ?under) (heavy ?top) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?top)) (not (on ?top ?under)) (holding ?c ?top) (clear ?under))
  )

  (:action stack
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (holding ?c ?top) (clear ?under) (not (sealed ?top)) (not (marked ?under)))
    :effect (and (handempty ?c) (clear ?top) (on ?top ?under) (not (holding ?c ?top)) (not (clear ?under)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (holding ?c ?top) (clear ?under) (heavy ?top) (heavy-capable ?c) (not (sealed ?top)) (not (marked ?under)))
    :effect (and (handempty ?c) (clear ?top) (on ?top ?under) (not (holding ?c ?top)) (not (clear ?under)))
  )
)
