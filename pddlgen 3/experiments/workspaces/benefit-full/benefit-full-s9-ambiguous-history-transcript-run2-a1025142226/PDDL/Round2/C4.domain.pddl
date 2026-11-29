(define (domain blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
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

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pick-up-from-flagged-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (flagged ?t) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action unstack
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (handempty ?c) (clear ?top) (on ?top ?under) (not (heavy ?top)))
    :effect (and (not (handempty ?c)) (holding ?c ?top) (not (on ?top ?under)) (clear ?under) (not (clear ?top)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (handempty ?c) (clear ?top) (on ?top ?under) (heavy ?top) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?top) (not (on ?top ?under)) (clear ?under) (not (clear ?top)))
  )

  (:action stack
    :parameters (?c - crane ?top - block ?under - block)
    :precondition (and (holding ?c ?top) (clear ?under) (not (marked ?under)) (not (sealed ?top)))
    :effect (and (handempty ?c) (not (holding ?c ?top)) (on ?top ?under) (clear ?top) (not (clear ?under)))
  )
)
