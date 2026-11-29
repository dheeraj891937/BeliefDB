(define (domain crane-blocksworld-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?b - block)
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

  (:action pick-up-from-table-heavy-crane
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pick-up-from-table-standard-crane
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (not (heavy ?b)) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action unstack-heavy-crane
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (on ?b ?below))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?below)) (not (clear ?b)) (clear ?below))
  )

  (:action unstack-standard-crane
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (not (heavy ?b)) (clear ?b) (on ?b ?below))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?below)) (not (clear ?b)) (clear ?below))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (holding ?c ?b) (clear ?below) (not (marked ?below)) (not (sealed ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?below) (clear ?b) (not (clear ?below)))
  )
)
