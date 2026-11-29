(define (domain blocksworld-crane-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x - object)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (holding ?c - crane ?b - block)
    (handempty ?c - crane)
    (heavy ?x - object)
    (heavy-capable ?c - crane)
    (marked ?x - object)
    (sealed ?x - object)
    (flagged ?x - object)
    (table-full ?t - table)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (marked ?b)) (not (flagged ?b)) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (marked ?b)) (not (flagged ?b)) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (marked ?b1)) (not (flagged ?b1)) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (marked ?b1)) (not (flagged ?b1)) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (flagged ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )
)
