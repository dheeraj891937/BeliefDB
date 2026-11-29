(define (domain crane-blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane table block - object)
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

  (:action pickup-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action pickup-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (table-full ?t)) (holding ?c ?b))
  )

  (:action unstack-from-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (clear ?b2) (holding ?c ?b1))
  )

  (:action unstack-from-block-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b1) (clear ?b1) (on ?b1 ?b2))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (clear ?b2) (holding ?c ?b1))
  )

  (:action putdown-to-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack-on-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (clear ?b2)) (on ?b1 ?b2) (not (holding ?c ?b1)))
  )
)
