(define (domain crane-blocks-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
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

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (heavy ?b)) (not (flagged ?t)) (not (marked ?b)))
    :effect (and (not (ontable ?b ?t)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)) (not (marked ?b)))
    :effect (and (not (ontable ?b ?t)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pickup-block-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (not (heavy ?b)) (not (marked ?b)))
    :effect (and (not (on ?b ?under)) (not (handempty ?c)) (clear ?under) (holding ?c ?b))
  )

  (:action pickup-block-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (on ?b ?under)) (not (handempty ?c)) (clear ?under) (holding ?c ?b))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (not (clear ?under)) (handempty ?c) (on ?b ?under) (clear ?b))
  )
)
