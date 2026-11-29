(define (domain crane-blocksworld-c5)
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
    :parameters (?c - object ?x - object ?t - object)
    :precondition (and (handempty ?c) (clear ?x) (ontable ?x ?t) (not (flagged ?t)) (not (heavy ?x)) (not (sealed ?x)))
    :effect (and (not (handempty ?c)) (not (ontable ?x ?t)) (not (clear ?x)) (holding ?c ?x) (not (table-full ?t)))
  )

  (:action pickup-from-table-restricted
    :parameters (?c - object ?x - object ?t - object)
    :precondition (and (handempty ?c) (clear ?x) (ontable ?x ?t) (not (flagged ?t)) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (ontable ?x ?t)) (not (clear ?x)) (holding ?c ?x) (not (table-full ?t)))
  )

  (:action putdown-to-table
    :parameters (?c - object ?x - object ?t - object)
    :precondition (and (holding ?c ?x) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?x)) (ontable ?x ?t) (clear ?x) (table-full ?t))
  )

  (:action unstack
    :parameters (?c - object ?x - object ?y - object)
    :precondition (and (handempty ?c) (clear ?x) (on ?x ?y) (not (heavy ?x)) (not (sealed ?x)))
    :effect (and (not (handempty ?c)) (not (on ?x ?y)) (not (clear ?x)) (clear ?y) (holding ?c ?x))
  )

  (:action unstack-restricted
    :parameters (?c - object ?x - object ?y - object)
    :precondition (and (handempty ?c) (clear ?x) (on ?x ?y) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (on ?x ?y)) (not (clear ?x)) (clear ?y) (holding ?c ?x))
  )

  (:action stack
    :parameters (?c - object ?x - object ?y - object)
    :precondition (and (holding ?c ?x) (clear ?y) (not (marked ?y)))
    :effect (and (handempty ?c) (not (holding ?c ?x)) (on ?x ?y) (not (clear ?y)) (clear ?x))
  )
)
