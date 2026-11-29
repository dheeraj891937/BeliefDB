(define (domain crane-blocksworld-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?x - block)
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
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-light-from-block
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (on ?b ?below)) (not (clear ?b)) (holding ?c ?b) (clear ?below))
  )

  (:action pick-up-heavy-from-block
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (on ?b ?below)) (not (clear ?b)) (holding ?c ?b) (clear ?below))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)))
  )

  (:action stack-on-block
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (holding ?c ?b) (clear ?below) (not (sealed ?b)) (not (marked ?below)))
    :effect (and (handempty ?c) (on ?b ?below) (clear ?b) (not (clear ?below)) (not (holding ?c ?b)))
  )
)
