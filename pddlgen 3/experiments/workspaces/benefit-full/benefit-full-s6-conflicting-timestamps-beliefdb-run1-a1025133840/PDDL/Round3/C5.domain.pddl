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
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (ontable ?b ?t) (clear ?b) (handempty ?c) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (ontable ?b ?t) (clear ?b) (handempty ?c) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pick-up-from-block-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?under) (clear ?b) (handempty ?c) (not (heavy ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (clear ?under) (holding ?c ?b))
  )

  (:action pick-up-from-block-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (on ?b ?under) (clear ?b) (handempty ?c) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (clear ?under) (holding ?c ?b))
  )

  (:action put-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)) (not (sealed ?under)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (on ?b ?under) (clear ?b) (not (clear ?under)))
  )
)
