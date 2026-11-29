(define (domain blocksworld-crane-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?x - block ?y - block)
    (ontable ?x - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?x - block ?t - table)
    :precondition (and (ontable ?x ?t) (clear ?x) (handempty ?c) (not (flagged ?t)) (not (heavy ?x)) (not (sealed ?x)))
    :effect (and (not (ontable ?x ?t)) (not (clear ?x)) (not (handempty ?c)) (holding ?c ?x) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?x - block ?t - table)
    :precondition (and (ontable ?x ?t) (clear ?x) (handempty ?c) (not (flagged ?t)) (heavy ?x) (heavy-capable ?c) (not (sealed ?x)))
    :effect (and (not (ontable ?x ?t)) (not (clear ?x)) (not (handempty ?c)) (holding ?c ?x) (not (table-full ?t)))
  )

  (:action put-down-to-table
    :parameters (?c - crane ?x - block ?t - table)
    :precondition (and (holding ?c ?x) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?x)) (handempty ?c) (ontable ?x ?t) (clear ?x))
  )

  (:action stack
    :parameters (?c - crane ?x - block ?y - block)
    :precondition (and (holding ?c ?x) (clear ?y) (not (marked ?y)) (not (sealed ?x)))
    :effect (and (not (holding ?c ?x)) (handempty ?c) (on ?x ?y) (clear ?x) (not (clear ?y)))
  )

  (:action unstack
    :parameters (?c - crane ?x - block ?y - block)
    :precondition (and (on ?x ?y) (clear ?x) (handempty ?c) (not (heavy ?x)) (not (sealed ?x)))
    :effect (and (not (on ?x ?y)) (not (clear ?x)) (not (handempty ?c)) (holding ?c ?x) (clear ?y))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?x - block ?y - block)
    :precondition (and (on ?x ?y) (clear ?x) (handempty ?c) (heavy ?x) (heavy-capable ?c) (not (sealed ?x)))
    :effect (and (not (on ?x ?y)) (not (clear ?x)) (not (handempty ?c)) (holding ?c ?x) (clear ?y))
  )
)
