(define (domain crane-blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (holding ?c - crane ?b - block)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (flagged ?t - table)
    (sealed ?b - block)
    (marked ?b - block)
    (table-full ?t - table)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pick-up-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (not (clear ?b)) (clear ?under))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (sealed ?b)) (not (marked ?under)) (not (sealed ?under)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )
)
