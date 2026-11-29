(define (domain crane-blocksworld-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?below)) (clear ?below) (holding ?c ?b))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?below)) (clear ?below) (holding ?c ?b))
  )

  (:action put-down
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (holding ?c ?b) (clear ?below) (not (marked ?below)) (not (sealed ?b)) (not (sealed ?below)))
    :effect (and (handempty ?c) (clear ?b) (not (clear ?below)) (on ?b ?below) (not (holding ?c ?b)))
  )
)
