(define (domain crane-blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?x)
    (flagged ?t)
    (handempty ?c)
    (heavy ?b)
    (heavy-capable ?c)
    (marked ?b)
    (on ?b1 ?b2)
    (ontable ?b ?t)
    (sealed ?b)
    (table-full ?t)
    (holding ?c ?b)
  )

  (:action pick-up-from-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-block-light
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (on ?b ?below)) (not (clear ?b)) (holding ?c ?b) (clear ?below))
  )

  (:action pick-up-from-block-heavy
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (heavy ?b) (heavy-capable ?c))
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
