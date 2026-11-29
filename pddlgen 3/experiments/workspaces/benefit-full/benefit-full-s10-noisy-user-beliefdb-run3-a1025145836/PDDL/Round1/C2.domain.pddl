(define (domain crane-blocksworld-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?x)
    (flagged ?t)
    (handempty ?c)
    (heavy ?b)
    (heavy-capable ?c)
    (marked ?x)
    (on ?b1 ?b2)
    (ontable ?b ?t)
    (sealed ?b)
    (table-full ?t)
    (holding ?c ?b)
  )

  (:action pick-up-light-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-heavy-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?under) (not (clear ?under)) (clear ?b))
  )
)
