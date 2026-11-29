(define (domain crane-blocksworld-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - object ?b - object)
  )

  (:action pick-up-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t)) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (heavy ?b)) (not (marked ?b)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (not (on ?b ?under)) (not (clear ?b)) (clear ?under) (holding ?c ?b))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (on ?b ?under)) (not (clear ?b)) (clear ?under) (holding ?c ?b))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (on ?b ?under) (clear ?b) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
