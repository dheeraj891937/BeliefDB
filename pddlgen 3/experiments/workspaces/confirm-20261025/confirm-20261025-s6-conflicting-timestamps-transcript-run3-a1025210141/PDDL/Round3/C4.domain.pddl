(define (domain crane-blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x1 - object)
    (flagged ?x1 - object)
    (handempty ?x1 - object)
    (heavy ?x1 - object)
    (heavy-capable ?x1 - object)
    (marked ?x1 - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - object ?x - object)
  )

  (:action pickup-from-table
    :parameters (?c - crane ?x - block ?t - table)
    :precondition (and (handempty ?c) (clear ?x) (ontable ?x ?t) (not (flagged ?t)) (not (heavy ?x)) (not (sealed ?x)))
    :effect (and (not (handempty ?c)) (not (ontable ?x ?t)) (not (clear ?x)) (holding ?c ?x) (not (table-full ?t)))
  )

  (:action pickup-from-table-heavy
    :parameters (?c - crane ?x - block ?t - table)
    :precondition (and (handempty ?c) (clear ?x) (ontable ?x ?t) (not (flagged ?t)) (heavy ?x) (heavy-capable ?c) (not (sealed ?x)))
    :effect (and (not (handempty ?c)) (not (ontable ?x ?t)) (not (clear ?x)) (holding ?c ?x) (not (table-full ?t)))
  )

  (:action putdown-to-table
    :parameters (?c - crane ?x - block ?t - table)
    :precondition (and (holding ?c ?x) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?x)) (ontable ?x ?t) (clear ?x) (table-full ?t))
  )

  (:action unstack
    :parameters (?c - crane ?x - block ?y - block)
    :precondition (and (handempty ?c) (clear ?x) (on ?x ?y) (not (heavy ?x)) (not (marked ?y)) (not (sealed ?x)))
    :effect (and (not (handempty ?c)) (not (on ?x ?y)) (not (clear ?x)) (clear ?y) (holding ?c ?x))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?x - block ?y - block)
    :precondition (and (handempty ?c) (clear ?x) (on ?x ?y) (heavy ?x) (heavy-capable ?c) (not (marked ?y)) (not (sealed ?x)))
    :effect (and (not (handempty ?c)) (not (on ?x ?y)) (not (clear ?x)) (clear ?y) (holding ?c ?x))
  )

  (:action stack
    :parameters (?c - crane ?x - block ?y - block)
    :precondition (and (holding ?c ?x) (clear ?y) (not (marked ?y)))
    :effect (and (handempty ?c) (not (holding ?c ?x)) (on ?x ?y) (not (clear ?y)) (clear ?x))
  )
)
