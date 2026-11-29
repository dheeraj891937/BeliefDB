(define (domain blocksworld-crane-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (holding ?c - crane ?b - block)
    (handempty ?c - crane)
    (table-full ?t - table)
    (flagged ?t - table)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (sealed ?b - block)
    (marked ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action unstack
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (not (heavy ?b)) (not (sealed ?below)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?below)) (not (clear ?b)) (clear ?below))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (heavy ?b) (heavy-capable ?c) (not (sealed ?below)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?below)) (not (clear ?b)) (clear ?below))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (holding ?c ?b) (clear ?below) (not (sealed ?b)) (not (marked ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?below) (clear ?b) (not (clear ?below)))
  )
)
