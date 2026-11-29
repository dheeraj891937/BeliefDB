(define (domain crane-blocksworld-c3)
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
    :precondition (and (ontable ?b ?t) (clear ?b) (handempty ?c) (not (heavy ?b)) (not (flagged ?t)) (not (sealed ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (not (table-full ?t)) (holding ?c ?b) (not (marked ?b)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (ontable ?b ?t) (clear ?b) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)) (not (sealed ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (not (table-full ?t)) (holding ?c ?b) (not (marked ?b)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?under) (clear ?b) (handempty ?c) (not (heavy ?b)) (not (sealed ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under) (not (marked ?b)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?under) (clear ?b) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under) (not (marked ?b)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)))
  )
)
